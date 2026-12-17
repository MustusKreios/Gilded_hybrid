"""Gilded hybrid renderer: 3D sets painted in the Gilded Illumination look, with flat 2D cutout
characters standing in them as paper standees (camera-facing cards).

Headless OpenGL 3.3 through moderngl (EGL on Linux and Modal, the normal driver on Windows and macOS,
Mesa llvmpipe on a CPU-only machine). Every frame is a pure function of the frame number.

Sets v2 ("defined sets"): the set is no longer flat pigment on flat pigment. What changed, and why
(measured against the 2.5D stickman reference, see style/DEFINED_SETS.md):
  * painted surface patterns per material (planks, wallpaper, tiles, hollow blocks, corrugated
    sheet, product labels, plaster, awning stripes, cloth, metal), fixed to the surface;
  * contact shading (screen-space ambient occlusion) in every corner, under every shelf and
    around the characters' feet, plus a soft contact shadow under each standee;
  * a deeper, cooler shade cut, a small per-object tone change so neighbouring pieces separate;
  * look['paint'] = 'modelled' (default) turns the sun into a soft terminator with sky/ground
    bounce and gives the lamp a real fall-off (the Gilded rings stay, fainter);
    look['paint'] = 'strict' keeps the Gilded two-value cut and hard lamp rings;
  * near-black ink that is thicker near the lens and thinner far away;
  * depth haze toward a set colour (atmospheric perspective) and a lens blur (look['dof'] in px
    at 1080 wide, 0 = off) focused on the camera target;
  * a set-only grade (saturation, contrast). Character standees are never graded, hazed or
    shaded by the AO: they stay exactly as drawn.

Passes per frame
  1. shadow : depth from the key light (sun). Standees cast and receive shadows.
  2. main   : set geometry (pigment, pattern, light) and standee cards into a G-buffer.
  3. post   : ink lines, white-lead strokes, contact shading, haze, gold glow, grade, vignette.
  4. lens   : depth-of-field gather (only when look['dof'] > 0).
The result is supersampled and box-filtered down by the caller.
"""
import os, sys, math
import numpy as np
import moderngl

# ---------------------------------------------------------------- maths
def hexc(h):
    h = h.lstrip('#'); return tuple(int(h[i:i + 2], 16) / 255 for i in (0, 2, 4))

def shade_of(c, k=0.68, cool=0.10):
    """The 'second cut' shade of a pigment: darker and cooler, never black.
    (v1 used k=0.72, cool=0.06; the deeper cut is one of the v2 changes.)"""
    r, g, b = c
    return (r * k * (1 - cool), g * k * (1 - cool * 0.4), min(1.0, b * k * (1 + cool)))

def normalize(v):
    v = np.asarray(v, np.float64); return v / np.linalg.norm(v)

def perspective(fovy_deg, aspect, near, far):
    f = 1.0 / math.tan(math.radians(fovy_deg) / 2)
    m = np.zeros((4, 4)); m[0, 0] = f / aspect; m[1, 1] = f
    m[2, 2] = (far + near) / (near - far); m[2, 3] = 2 * far * near / (near - far); m[3, 2] = -1
    return m

def ortho(l, r, b, t, n, f):
    m = np.eye(4)
    m[0, 0] = 2 / (r - l); m[1, 1] = 2 / (t - b); m[2, 2] = -2 / (f - n)
    m[0, 3] = -(r + l) / (r - l); m[1, 3] = -(t + b) / (t - b); m[2, 3] = -(f + n) / (f - n)
    return m

def look_at(eye, target, up=(0, 1, 0)):
    eye = np.asarray(eye, np.float64); fwd = normalize(np.asarray(target) - eye)
    right = normalize(np.cross(fwd, up)); u = np.cross(right, fwd)
    m = np.eye(4); m[0, :3] = right; m[1, :3] = u; m[2, :3] = -fwd
    m[:3, 3] = -m[:3, :3] @ eye
    return m

def rot_y(a):
    c, s = math.cos(a), math.sin(a); m = np.eye(4); m[0, 0] = c; m[0, 2] = s; m[2, 0] = -s; m[2, 2] = c; return m

def rot_x(a):
    c, s = math.cos(a), math.sin(a); m = np.eye(4); m[1, 1] = c; m[1, 2] = -s; m[2, 1] = s; m[2, 2] = c; return m

def rot_z(a):
    c, s = math.cos(a), math.sin(a); m = np.eye(4); m[0, 0] = c; m[0, 1] = -s; m[1, 0] = s; m[1, 1] = c; return m

def translate(x, y, z):
    m = np.eye(4); m[:3, 3] = (x, y, z); return m

def glmat(m):
    return np.asarray(m, np.float32).T.tobytes()   # column-major for GLSL

# ---------------------------------------------------------------- materials and kit of solids
KIND_PIGMENT, KIND_GOLD, KIND_EMISSIVE = 0.0, 1.0, 2.0

# painted surface patterns (v2). A pattern rides in the vertex 'kind' value as kind + 4 * pattern,
# so the vertex layout is unchanged and v1 sets still load.
PATTERNS = dict(none=0, planks=1, wallpaper=2, tiles=3, blocks=4, corrugated=5, label=6,
                plaster=7, stripes=8, cloth=9, metal=10, boards=11, grass=12, dirt=13, cobble=14)

class Mat:
    """A mineral pigment: fill, its shade cut, a kind (pigment, gold leaf, emissive) and, new in v2,
    a painted pattern (one of PATTERNS, e.g. Mat('3f8f7a', pattern='planks'))."""
    def __init__(self, fill, shade=None, kind=KIND_PIGMENT, pattern=None):
        self.fill = hexc(fill) if isinstance(fill, str) else tuple(fill)
        self.shade = (hexc(shade) if isinstance(shade, str) else tuple(shade)) if shade else shade_of(self.fill)
        self.kind = kind
        self.pattern = PATTERNS[pattern] if isinstance(pattern, str) else int(pattern or 0)

    @property
    def code(self):
        return float(self.kind) + 4.0 * self.pattern

    def with_pattern(self, pattern):
        m = Mat(self.fill, self.shade, self.kind, pattern); return m

class Builder:
    """Collects triangles for one static set. Each solid gets its own object id, so the ink pass
    draws a line where two paper pieces meet even if they are flush."""
    def __init__(self):
        self.v = []; self.next_id = 1

    def _id(self, oid):
        if oid is None:
            oid = self.next_id; self.next_id = (self.next_id % 250) + 1
        return float(oid)

    def _row(self, q, n, mat, oid):
        return (*q, *n, *mat.fill, *mat.shade, getattr(mat, 'code', mat.kind), oid)

    def tri(self, p, n, mat, oid):
        for q in p:
            self.v.append(self._row(q, n, mat, oid))

    def quad(self, a, b, c, d, mat, oid, n=None):
        a, b, c, d = (np.asarray(x, np.float64) for x in (a, b, c, d))
        n = normalize(np.cross(b - a, d - a)) if n is None else n
        self.tri((a, b, c), n, mat, oid); self.tri((a, c, d), n, mat, oid)

    def box(self, x0, y0, z0, x1, y1, z1, mat, xf=None, oid=None):
        oid = self._id(oid)
        P = np.array([[x0, y0, z0], [x1, y0, z0], [x1, y1, z0], [x0, y1, z0],
                      [x0, y0, z1], [x1, y0, z1], [x1, y1, z1], [x0, y1, z1]], np.float64)
        if xf is not None:
            P = (np.c_[P, np.ones(8)] @ np.asarray(xf).T)[:, :3]
        faces = [(4, 5, 6, 7), (1, 0, 3, 2), (0, 4, 7, 3), (5, 1, 2, 6), (3, 7, 6, 2), (0, 1, 5, 4)]
        for f in faces:
            self.quad(*(P[i] for i in f), mat, oid)
        return oid

    def cylinder(self, cx, y0, cz, r, h, mat, segs=24, cap=True, oid=None, r_top=None, xf=None):
        oid = self._id(oid); r_top = r if r_top is None else r_top
        def X(p):
            if xf is None: return np.asarray(p, np.float64)
            return (np.asarray(xf) @ np.r_[p, 1.0])[:3]
        def NX(n):
            if xf is None: return np.asarray(n, np.float64)
            return normalize(np.asarray(xf)[:3, :3] @ n)
        for i in range(segs):
            a0 = 2 * math.pi * i / segs; a1 = 2 * math.pi * (i + 1) / segs
            p0 = (cx + r * math.cos(a0), y0, cz + r * math.sin(a0)); p1 = (cx + r * math.cos(a1), y0, cz + r * math.sin(a1))
            q0 = (cx + r_top * math.cos(a0), y0 + h, cz + r_top * math.sin(a0)); q1 = (cx + r_top * math.cos(a1), y0 + h, cz + r_top * math.sin(a1))
            slope = (r - r_top) / h
            n0 = NX(normalize((math.cos(a0), slope, math.sin(a0)))); n1 = NX(normalize((math.cos(a1), slope, math.sin(a1))))
            for tri, ns in (((p0, q1, p1), (n0, n1, n1)), ((p0, q0, q1), (n0, n0, n1))):
                for q, n in zip(tri, ns):
                    self.v.append(self._row(X(q), n, mat, oid))
            if cap:
                top = X((cx, y0 + h, cz)); bot = X((cx, y0, cz))
                self.tri((top, X(q1), X(q0)), NX((0, 1, 0)), mat, oid)
                self.tri((bot, X(p0), X(p1)), NX((0, -1, 0)), mat, oid)
        return oid

    def sphere(self, cx, cy, cz, rx, ry, rz, mat, segs=18, rings=10, oid=None):
        oid = self._id(oid)
        def pt(i, j):
            th = math.pi * j / rings; ph = 2 * math.pi * i / segs
            n = (math.sin(th) * math.cos(ph), math.cos(th), math.sin(th) * math.sin(ph))
            return (cx + rx * n[0], cy + ry * n[1], cz + rz * n[2]), normalize((n[0] / rx, n[1] / ry, n[2] / rz))
        for j in range(rings):
            for i in range(segs):
                a, na = pt(i, j); b, nb = pt(i + 1, j); c, nc = pt(i + 1, j + 1); d, nd = pt(i, j + 1)
                for tri in ((a, na), (c, nc), (b, nb)), ((a, na), (d, nd), (c, nc)):
                    for q, n in tri:
                        self.v.append(self._row(q, n, mat, oid))
        return oid

    def array(self):
        return np.asarray(self.v, np.float32)

# ---------------------------------------------------------------- shaders
SET_VS = """
#version 330
uniform mat4 VP; uniform mat4 LVP;
in vec3 in_pos; in vec3 in_nrm; in vec3 in_fill; in vec3 in_shade; in float in_kind; in float in_id;
out vec3 v_wp; out vec3 v_n; out vec3 v_fill; out vec3 v_shade; flat out float v_kind; flat out float v_id; out vec4 v_ls;
void main(){
  v_wp = in_pos; v_n = in_nrm; v_fill = in_fill; v_shade = in_shade; v_kind = in_kind; v_id = in_id;
  v_ls = LVP * vec4(in_pos, 1.0);
  gl_Position = VP * vec4(in_pos, 1.0);
}
"""

COMMON_FS = """
uniform sampler2D shadowMap; uniform vec3 L; uniform float shadowTexel;
uniform vec3 lampPos; uniform float lampK; uniform vec3 lampCol;
uniform vec3 lampBoxA0; uniform vec3 lampBoxA1; uniform vec3 lampBoxB0; uniform vec3 lampBoxB1;   // where the lamp reaches (its room)
uniform float dimK; uniform float paperK;
float hash(vec2 p){ return fract(sin(dot(p, vec2(127.1, 311.7))) * 43758.5453); }
float hash3(vec3 p){ return fract(sin(dot(p, vec3(127.1, 311.7, 74.7))) * 43758.5453); }
float vnoise(vec2 p){ vec2 i = floor(p), f = fract(p); f = f*f*(3.0-2.0*f);
  return mix(mix(hash(i), hash(i+vec2(1,0)), f.x), mix(hash(i+vec2(0,1)), hash(i+vec2(1,1)), f.x), f.y); }
float fbm(vec2 p){ return 0.55 * vnoise(p) + 0.30 * vnoise(p * 2.03 + 7.1) + 0.15 * vnoise(p * 4.1 + 3.3); }
// paper: fixed to the surface, so it never swims when the camera moves
float paper(vec2 p){
  float g = 0.030 * (vnoise(p * 900.0) - 0.5) * 2.0;         // tooth
  g += 0.030 * (vnoise(p * 42.0) - 0.5) * 2.0;                // mottle
  float fib = smoothstep(0.82, 0.97, vnoise(vec2(p.x * 160.0, p.y * 18.0)));   // short fibres
  return 1.0 + paperK * (g - 0.045 * fib);
}
float sunShadow(vec4 ls, float bias){
  vec3 p = ls.xyz / ls.w * 0.5 + 0.5;
  if (p.x < 0.0 || p.x > 1.0 || p.y < 0.0 || p.y > 1.0 || p.z > 1.0) return 1.0;
  float s = 0.0;
  for (int i = -1; i <= 1; i++) for (int j = -1; j <= 1; j++){
    float d = texture(shadowMap, p.xy + vec2(i, j) * shadowTexel * 1.5).r;
    s += (p.z - bias > d) ? 0.0 : 1.0;
  }
  return s / 9.0;
}
float inBox(vec3 p, vec3 a, vec3 b){ return step(a.x, p.x) * step(a.y, p.y) * step(a.z, p.z) * step(p.x, b.x) * step(p.y, b.y) * step(p.z, b.z); }
float lampRoom(vec3 wp){ return max(inBox(wp, lampBoxA0, lampBoxA1), inBox(wp, lampBoxB0, lampBoxB1)); }
// lamp light inside the picture: hard paper rings (the Gilded signature)
float lampRings(vec3 wp){
  if (lampRoom(wp) < 0.5) return 0.0;
  float d = length(wp - lampPos);
  return lampK * (0.42 * smoothstep(1.25, 1.18, d) + 0.30 * smoothstep(2.1, 2.02, d) + 0.22 * smoothstep(3.1, 3.0, d));
}
"""

SET_FS = """
#version 330
""" + COMMON_FS + """
uniform float glintX; uniform float goldLit; uniform vec3 coinC; uniform float coinR;
uniform float paintMode; uniform vec3 hemiSky; uniform vec3 hemiGround; uniform float lampSoft; uniform float ringK;
uniform float texK; uniform float jitterK; uniform float grimeK;
uniform vec4 feet[8]; uniform int nFeet; uniform float footK;
uniform vec3 eyeP; uniform float shineK;               // metal gleam (the study: only metal gets a highlight)
in vec3 v_wp; in vec3 v_n; in vec3 v_fill; in vec3 v_shade; flat in float v_kind; flat in float v_id; in vec4 v_ls;
layout(location=0) out vec4 o_col; layout(location=1) out vec4 o_nid;

// painted patterns. Returns (value multiplier, seam darkness 0..1, cream mix 0..1)
vec3 pattern(float pat, vec3 wp, vec3 n, float id){
  vec3 an = abs(n);
  bool flat_ = an.y > 0.6;
  float h = flat_ ? wp.z : (an.x > an.z ? wp.z : wp.x);      // across the surface
  float v = flat_ ? wp.x : wp.y;                             // along it
  float m = 1.0, seam = 0.0, cream = 0.0;
  float rid = hash(vec2(id, 3.7));
  if (pat < 0.5) return vec3(1.0, 0.0, 0.0);
  if (pat < 1.5 || (pat > 10.5 && pat < 11.5)) {             // 1 planks (vertical on walls, along x on floors) / 11 boards (horizontal on walls)
    float pitch = flat_ ? 0.15 : 0.13;
    float u = h, w = v;
    if (pat > 10.5 && !flat_) { u = wp.y; w = an.x > an.z ? wp.z : wp.x; pitch = 0.16; }
    float i = floor(u / pitch); float f = fract(u / pitch);
    float tone = 0.86 + 0.24 * hash(vec2(i, 11.0 + id * 0.01));
    float grain = fbm(vec2(u * 60.0, w * 2.2 + i * 7.0));
    float knot = smoothstep(0.93, 0.99, vnoise(vec2(u * 9.0, w * 1.3 + i * 3.0)));
    m = tone * (0.90 + 0.18 * grain) * (1.0 - 0.25 * knot);
    float lip = smoothstep(0.0, 0.10, f) * (1.0 - 0.10 * smoothstep(0.75, 1.0, f));   // a lit lip and a shaded lip on each board
    m *= 0.92 + 0.10 * lip;
    seam = 1.0 - smoothstep(0.0, 0.045, min(f, 1.0 - f));
    float joint = fract(w / 1.35 + hash(vec2(i, 5.0)));
    seam = max(seam, 0.8 * (1.0 - smoothstep(0.0, 0.006, min(joint, 1.0 - joint))));
  } else if (pat < 2.5) {                                    // 2 wallpaper: stripes and a small diamond motif
    float s = fract(h / 0.14);
    m = s < 0.5 ? 1.0 : 0.90;
    vec2 g = vec2(h / 0.14, v / 0.18);
    vec2 c = fract(g) - 0.5; c.x = fract(g.x + 0.5 * floor(g.y)) - 0.5;
    float dmd = 1.0 - smoothstep(0.10, 0.13, abs(c.x) + abs(c.y) * 0.8);
    m *= 1.0 - 0.16 * dmd;
    m *= 0.93 + 0.12 * fbm(wp.xy * 1.3 + wp.z);                // age
    seam = 0.35 * (1.0 - smoothstep(0.0, 0.03, min(s, 1.0 - s))) * 0.0;
  } else if (pat < 3.5) {                                    // 3 floor tiles: checker with grout
    vec2 g = flat_ ? wp.xz / 0.30 : vec2(h, v) / 0.30;
    vec2 c = floor(g), f = fract(g);
    float chk = mod(c.x + c.y, 2.0);
    m = (chk < 0.5 ? 1.0 : 0.80) * (0.94 + 0.10 * hash(c)) * (0.95 + 0.08 * fbm(g * 2.5));
    seam = 0.85 * (1.0 - smoothstep(0.0, 0.035, min(min(f.x, 1.0 - f.x), min(f.y, 1.0 - f.y))));
    cream = chk < 0.5 ? 0.18 : 0.0;
  } else if (pat < 4.5) {                                    // 4 hollow blocks, running bond, painted over
    vec2 g = vec2(h / 0.40, v / 0.20);
    g.x += 0.5 * mod(floor(g.y), 2.0);
    vec2 c = floor(g), f = fract(g);
    m = (0.93 + 0.12 * hash(c)) * (0.92 + 0.14 * fbm(vec2(h, v) * 7.0));
    seam = 0.65 * (1.0 - smoothstep(0.0, 0.05, min(min(f.x * 2.0, (1.0 - f.x) * 2.0), min(f.y, 1.0 - f.y))));
  } else if (pat < 5.5) {                                    // 5 corrugated sheet with rust streaks
    float r = 0.5 + 0.5 * sin(6.2832 * h / 0.076);
    m = 0.80 + 0.30 * r;
    float rust = smoothstep(0.55, 0.85, fbm(vec2(h * 3.0, v * 0.6)));
    m *= 1.0 - 0.22 * rust;
  } else if (pat < 6.5) {                                    // 6 product label: a cream band with a printed stripe
    float y = fract(wp.y * 4.5 + rid);
    float band = smoothstep(0.30, 0.32, y) * (1.0 - smoothstep(0.62, 0.64, y));
    cream = 0.75 * band;
    float stripe = smoothstep(0.44, 0.45, y) * (1.0 - smoothstep(0.50, 0.51, y));
    m = 1.0 - 0.45 * stripe * band;
    seam = 0.55 * (1.0 - smoothstep(0.0, 0.012, min(abs(y - 0.31), abs(y - 0.63))));
    float blot = 1.0 - smoothstep(0.035, 0.045, length(vec2(fract(h * 7.0 + rid) - 0.5, (y - 0.47) * 1.8) * vec2(0.14, 0.45)));
    m *= 1.0 - 0.35 * blot * band;
  } else if (pat < 7.5) {                                    // 7 plaster: mottle, water streaks
    m = 0.90 + 0.16 * fbm(vec2(h, v) * 1.6 + rid * 9.0);
    float streak = smoothstep(0.62, 0.9, vnoise(vec2(h * 6.0, v * 0.35)));
    m *= 1.0 - 0.10 * streak;
  } else if (pat < 8.5) {                                    // 8 awning stripes
    float s = fract((an.y > 0.2 ? wp.x : h) / 0.22);
    cream = s < 0.5 ? 0.72 : 0.0;
    m = 0.96 + 0.06 * vnoise(vec2(wp.x * 20.0, wp.z * 3.0));
    seam = 0.25 * (1.0 - smoothstep(0.0, 0.03, min(abs(s - 0.5), min(s, 1.0 - s))));
  } else if (pat < 9.5) {                                    // 9 cloth: weave and soft folds
    m = (0.94 + 0.06 * vnoise(vec2(h, v) * 220.0)) * (0.90 + 0.12 * (0.5 + 0.5 * sin(h * 26.0 + 2.0 * vnoise(vec2(v * 3.0, h)))));
  } else if (pat > 11.5 && pat < 12.5) {                    // 12 grass: mottled meadow, tuft strokes, flower specks
    vec2 g = wp.xz;
    m = 0.84 + 0.26 * fbm(g * 0.35 + rid * 5.0);               // broad colour drift across the field
    m *= 0.92 + 0.12 * fbm(g * 2.2);
    float blade = vnoise(vec2(g.x * 34.0, g.y * 9.0 + 3.0 * vnoise(g * 3.0)));
    m *= 1.0 - 0.20 * smoothstep(0.62, 0.86, blade);            // dark tuft strokes
    m *= 1.0 + 0.10 * smoothstep(0.70, 0.92, vnoise(vec2(g.x * 9.0 + 4.0, g.y * 28.0)));   // light blades
    vec2 c = floor(g / 0.11), f = fract(g / 0.11) - 0.5;
    float r = hash(c + 31.0);
    float dot_ = 1.0 - smoothstep(0.10, 0.18, length(f));
    if (r > 0.965) cream = 0.85 * dot_;                          // small pale flowers
    else if (r < 0.02) m *= 1.0 - 0.35 * dot_;                   // a dark clump
  } else if (pat > 12.5 && pat < 13.5) {                    // 13 dirt: packed earth, pebbles, cracks
    vec2 g = flat_ ? wp.xz : vec2(h, v);
    m = 0.86 + 0.22 * fbm(g * 0.9 + rid * 3.0);
    m *= 0.94 + 0.10 * fbm(g * 6.0);
    vec2 c = floor(g / 0.07), f = fract(g / 0.07) - 0.5;
    float r = hash(c + 9.0);
    float peb = 1.0 - smoothstep(0.14, 0.24, length(f * vec2(1.0, 1.3)));
    if (r > 0.90) { cream = 0.40 * peb; seam = 0.35 * (1.0 - smoothstep(0.20, 0.28, length(f))) * (1.0 - peb); }
    float crack = smoothstep(0.47, 0.5, vnoise(g * 3.0)) * (1.0 - smoothstep(0.5, 0.53, vnoise(g * 3.0)));
    m *= 1.0 - 0.18 * crack;
  } else if (pat > 13.5 && pat < 14.5) {                    // 14 cobble: rounded stones with dark joints
    vec2 g = (flat_ ? wp.xz : vec2(h, v)) / 0.22;
    g.x += 0.5 * mod(floor(g.y), 2.0);
    vec2 c = floor(g), f = fract(g) - 0.5;
    float d = max(abs(f.x) * 1.0, abs(f.y) * 1.15);
    m = (0.86 + 0.20 * hash(c)) * (0.94 + 0.10 * fbm(g * 3.0));
    m *= 1.06 - 0.16 * smoothstep(0.15, 0.45, length(f));       // rounded top
    seam = 0.8 * smoothstep(0.40, 0.47, d);
  } else {                                                   // 10 metal: brushed streaks
    m = 0.90 + 0.14 * vnoise(vec2(h * 3.0, v * 80.0)) + 0.06 * vnoise(vec2(h * 40.0, v));
  }
  return vec3(m, seam, cream);
}

void main(){
  vec3 n = normalize(v_n);
  if (!gl_FrontFacing) n = -n;
  float kind = mod(v_kind + 0.01, 4.0) - 0.01;
  float pat = floor((v_kind + 0.01) / 4.0);
  float ndl = dot(n, L);
  float sh = sunShadow(v_ls, 0.0016);
  float lit;
  if (paintMode < 0.5) {                                    // strict Gilded: one clean cut between fill and shade
    lit = smoothstep(0.05, 0.15, ndl) * sh;
    lit = smoothstep(0.30, 0.70, lit);
  } else {                                                  // modelled: soft terminator, the cast shadow still crisp
    lit = smoothstep(-0.12, 0.65, ndl) * smoothstep(0.15, 0.85, sh);
  }
  float j = (hash(vec2(v_id, 7.1)) - 0.5) * jitterK;        // each piece a touch lighter or darker than its neighbour
  vec3 fill = v_fill * (1.0 + j), shade = v_shade * (1.0 + j);
  vec3 col = mix(shade, fill, lit);
  vec3 an = abs(n);
  vec2 pp = an.y > 0.6 ? v_wp.xz : (an.x > an.z ? v_wp.zy : v_wp.xy);
  float rings = lampRings(v_wp);
  if (kind > 1.5) {                                         // emissive: a bulb, a lit window
    col = v_fill;
  } else if (kind > 0.5) {                                  // gold leaf: squares, seams, bole; shines only in light
    float s = 0.0085;
    vec2 g = an.y > 0.6 ? v_wp.xz : vec2(v_wp.x + v_wp.z, v_wp.y);
    vec2 cell = floor(g / s); vec2 fr = fract(g / s);
    float r1 = hash(cell), r2 = hash(cell + 17.3);
    vec3 dark = vec3(0.36, 0.22, 0.08), mid = vec3(0.79, 0.60, 0.24), warm = vec3(0.98, 0.84, 0.50);
    float tone = 0.80 + 0.35 * r1;
    vec3 gcol = mix(dark, mid, 0.30 + 0.45 * lit) * tone;
    float sweep = exp(-pow((v_wp.x * 0.8 + v_wp.z * 0.6 - glintX + (r2 - 0.5) * 0.05) / 0.035, 2.0));
    float glint = goldLit * (0.25 + 0.75 * sweep) * (0.45 + 0.55 * r2) + 0.25 * rings;
    gcol = mix(gcol, warm, min(0.82, glint));
    float seam = 1.0 - smoothstep(0.0, 0.09, min(min(fr.x, fr.y), min(1.0 - fr.x, 1.0 - fr.y)));
    gcol *= 1.0 - 0.45 * seam;
    if (r1 > 0.94 && fr.x > 0.3 && fr.x < 0.55 && fr.y > 0.4 && fr.y < 0.6) gcol = vec3(0.49, 0.16, 0.09);
    float rr = length(v_wp.xz - coinC.xz) / coinR;
    if (an.y > 0.6 && rr > 0.70 && rr < 0.78) gcol *= 0.62;
    col = gcol;
  } else {
    vec3 pt = pattern(pat, v_wp, n, v_id);
    vec3 creamC = vec3(0.96, 0.91, 0.80) * mix(0.66, 1.0, lit);
    col = mix(col, creamC, pt.z * texK);
    col *= mix(1.0, pt.x, texK);
    col *= 1.0 - 0.62 * pt.y * texK;
    if (paintMode > 0.5) {
      col *= mix(hemiGround, hemiSky, n.y * 0.5 + 0.5);     // sky from above, a darker bounce from below
      if (lampRoom(v_wp) > 0.5) {                           // the lamp falls off with distance and turns with the surface
        vec3 lv = lampPos - v_wp; float dl = length(lv);
        float nd = max(0.0, dot(n, lv / dl)) * 0.8 + 0.2;
        float fall = lampSoft * lampK / (1.0 + 0.9 * dl * dl);
        col *= 1.0 + fall * nd * lampCol * 1.6;
      }
      col *= 1.0 + ringK * rings * lampCol;
    } else {
      col *= 1.0 + rings * lampCol;
    }
    if (an.y < 0.6 && pat > 0.5) col *= mix(1.0 - grimeK, 1.0, smoothstep(0.02, 0.55, v_wp.y));   // dirt where walls meet the floor
  }
  // soft contact shadow under each standee's feet
  if (an.y > 0.6 && n.y > 0.0) {
    for (int i = 0; i < 8; i++) {
      if (i >= nFeet) break;
      vec4 ft = feet[i];
      if (abs(v_wp.y - ft.y) > 0.12) continue;
      vec2 d = (v_wp.xz - ft.xz) / vec2(ft.w, ft.w * 0.55);
      col *= 1.0 - footK * (1.0 - smoothstep(0.25, 1.0, length(d)));
    }
  }
  if (pat > 9.5 && pat < 10.5 && kind < 0.5 && shineK > 0.0) {
    // metal like the study's matcap iron: darks lifted off black, one broad soft bright band toward the sun,
    // and a small hot spot inside it. Only metal gets this; wood, ground and cards stay matt.
    vec3 vd = normalize(eyeP - v_wp);
    vec3 hv = normalize(L + vd);
    float nh = max(dot(n, hv), 0.0);
    float band = smoothstep(0.78, 0.93, nh) * (0.3 + 0.7 * sh);
    float spot = smoothstep(0.972, 0.99, nh) * sh;
    // a painted diagonal reflection streak across flat faces that look at the camera (shield rims, blades)
    float sw = fract((v_wp.x * 0.7 + v_wp.y * 0.75 - v_wp.z * 0.2) / 0.55);
    float streak = smoothstep(0.0, 0.05, sw) * (1.0 - smoothstep(0.09, 0.2, sw));
    band = max(band, 0.6 * streak * smoothstep(0.2, 0.7, dot(n, vd)) * (0.4 + 0.6 * sh));
    col = mix(col, col * 1.3 + vec3(0.05, 0.055, 0.07), 0.5 * shineK);
    col = mix(col, vec3(0.98, 0.96, 0.90), shineK * min(1.0, 0.7 * band + 0.6 * spot));
  }
  col *= paper(pp);
  if (kind < 0.5) col *= dimK; else if (kind < 1.5) col *= mix(1.0, dimK, 0.2);
  o_col = vec4(col, (kind < 0.5) ? lit : 0.0);
  o_nid = vec4(n * 0.5 + 0.5, v_id / 255.0);
}
"""

CARD_VS = """
#version 330
uniform mat4 VP; uniform mat4 LVP; uniform vec3 origin; uniform vec3 right; uniform vec3 up; uniform vec2 size;
in vec2 in_uv;
out vec2 v_uv; out vec3 v_wp; out vec4 v_ls;
void main(){
  vec3 wp = origin + right * (in_uv.x * size.x) + up * ((1.0 - in_uv.y) * size.y);
  v_uv = in_uv; v_wp = wp; v_ls = LVP * vec4(wp, 1.0);
  gl_Position = VP * vec4(wp, 1.0);
}
"""

CARD_FS = """
#version 330
""" + COMMON_FS + """
uniform sampler2D tex; uniform float unlit; uniform vec3 cardN; uniform float cardId; uniform vec3 shadeTint;
in vec2 v_uv; in vec3 v_wp; in vec4 v_ls;
layout(location=0) out vec4 o_col; layout(location=1) out vec4 o_nid;
void main(){
  vec4 t = texture(tex, v_uv);
  if (t.a < 0.5) discard;
  vec3 col = t.rgb;
  if (unlit < 0.5) {
    // a standee is painted flat: the set's shadow falls on it as one flat cut, the lamp as warm rings
    float sh = sunShadow(v_ls, 0.004);
    float lit = smoothstep(0.30, 0.70, sh);
    col *= mix(shadeTint, vec3(1.0), lit);
    col *= 1.0 + 0.6 * lampRings(v_wp) * lampCol;
    col *= paper(v_uv * vec2(1.2, 1.6));
    col *= mix(1.0, dimK, 0.85);
  } else {
    col *= mix(1.0, dimK, 0.9);
  }
  o_col = vec4(col, 0.0);
  o_nid = vec4(cardN * 0.5 + 0.5, cardId / 255.0);
}
"""

DEPTH_VS = """
#version 330
uniform mat4 LVP; in vec3 in_pos;
void main(){ gl_Position = LVP * vec4(in_pos, 1.0); }
"""
DEPTH_FS = """
#version 330
void main(){}
"""
CARD_DEPTH_VS = """
#version 330
uniform mat4 LVP; uniform vec3 origin; uniform vec3 right; uniform vec3 up; uniform vec2 size;
in vec2 in_uv; out vec2 v_uv;
void main(){
  vec3 wp = origin + right * (in_uv.x * size.x) + up * ((1.0 - in_uv.y) * size.y);
  v_uv = in_uv; gl_Position = LVP * vec4(wp, 1.0);
}
"""
CARD_DEPTH_FS = """
#version 330
uniform sampler2D tex; in vec2 v_uv;
void main(){ if (texture(tex, v_uv).a < 0.5) discard; }
"""

POST_VS = """
#version 330
in vec2 in_p; out vec2 uv;
void main(){ uv = in_p * 0.5 + 0.5; gl_Position = vec4(in_p, 0.0, 1.0); }
"""
POST_FS = """
#version 330
uniform sampler2D colT; uniform sampler2D nidT; uniform sampler2D depT;
uniform vec2 px; uniform float lineW; uniform float near; uniform float far; uniform float inkRef;
uniform vec3 ink; uniform vec3 whiteLead; uniform float wlK;
uniform vec2 glowP; uniform float glowK; uniform float glowR; uniform float aspect;
uniform mat3 Vrot; uniform float tanHalf; uniform float aoK; uniform float aoR;
uniform vec3 hazeCol; uniform float hazeK; uniform float hazeStart; uniform float hazeLen; uniform float skyHaze;
uniform float setSat; uniform float setContrast; uniform float setExpo; uniform float vigK;
uniform float inkMin; uniform float inkFade; uniform float inkFadeStart; uniform float inkFadeLen;
in vec2 uv; out vec4 o;
float hash(vec2 p){ return fract(sin(dot(p, vec2(127.1, 311.7))) * 43758.5453); }
float linz(vec2 p){ float z = texture(depT, p).r * 2.0 - 1.0; return 2.0 * near * far / (far + near - z * (far - near)); }
vec3 vpos(vec2 p){ float z = linz(p); vec2 ndc = p * 2.0 - 1.0; return vec3(ndc.x * tanHalf * aspect * z, ndc.y * tanHalf * z, -z); }
bool isCard(float a){ return a > 253.5 / 255.0; }          // character standees (255) and the sky (254)
float edgeAt(vec2 p, float d){
  vec4 c = texture(nidT, p); float zc = linz(p);
  if (c.a > 254.5 / 255.0) return 0.0;                       // standees carry their own ink
  float e = 0.0;
  vec2 offs[4] = vec2[4](vec2(1,0), vec2(0,1), vec2(1,1), vec2(1,-1));
  for (int i = 0; i < 4; i++){
    vec2 o1 = offs[i] * d * px;
    vec4 a = texture(nidT, p + o1), b = texture(nidT, p - o1);
    float za = linz(p + o1), zb = linz(p - o1);
    bool ca = a.a > 254.5 / 255.0, cb = b.a > 254.5 / 255.0;
    if (!ca && abs(a.a - c.a) > 0.5 / 255.0) e = 1.0;         // two paper pieces meet
    if (!cb) { if (abs(b.a - c.a) > 0.5 / 255.0) e = 1.0; }
    if (!ca && !cb) {
      float lap = abs(za + zb - 2.0 * zc) / zc;
      if (lap > 0.012) e = 1.0;
      vec3 nc = c.xyz * 2.0 - 1.0, na = a.xyz * 2.0 - 1.0, nb = b.xyz * 2.0 - 1.0;
      if (dot(nc, na) < 0.80 || dot(nc, nb) < 0.80) e = 1.0;
    }
  }
  return e;
}
// contact shading: screen-space ambient occlusion (the 'Alchemy' estimator), radius aoR metres
float occlusion(vec2 p, vec4 c){
  vec3 P = vpos(p); float z = -P.z;
  vec3 N = normalize(Vrot * (c.xyz * 2.0 - 1.0));
  float rv = aoR / (2.0 * tanHalf * z);                      // the radius in screen-height units
  float rot = hash(p / px) * 6.2832;
  float occ = 0.0; const int NS = 14;
  for (int i = 0; i < NS; i++) {
    float t = (float(i) + 0.5) / float(NS);
    float a = rot + t * 6.2832 * 3.0;
    vec2 off = vec2(cos(a) / aspect, sin(a)) * rv * sqrt(t);
    vec3 S = vpos(p + off); vec3 v = S - P;
    float vv = dot(v, v);
    float range = 1.0 - smoothstep(aoR * 0.9, aoR * 1.8, sqrt(vv));
    occ += range * max(0.0, dot(v, N) - 0.004 * z) / (vv + 0.0004);
  }
  return clamp(1.0 - 2.0 * 0.6 * occ / float(NS) * aoR, 0.0, 1.0);
}
void main(){
  vec4 c = texture(colT, uv);
  vec4 nid = texture(nidT, uv);
  vec3 col = c.rgb;
  float z = linz(uv);
  bool card = isCard(nid.a);
  if (!card) {
    float ao = occlusion(uv, nid);
    col *= mix(1.0, ao, aoK);
    col *= setExpo;
    float l = dot(col, vec3(0.299, 0.587, 0.114));
    col = mix(vec3(l), col, setSat);
    col = max(vec3(0.0), (col - 0.45) * setContrast + 0.45);
  }
  float wz = clamp(inkRef / max(z, 0.05), inkMin, 1.5);      // thicker ink near the lens, thinner far away
  float e = edgeAt(uv, lineW * wz);
  if (c.a > 0.5 && e < 0.5) {                                 // white-lead stroke beside the ink on lit faces
    float e2 = edgeAt(uv, lineW * wz * 2.4);
    col = mix(col, whiteLead, wlK * e2);
  }
  float far_ = 1.0 - exp(-max(0.0, z - inkFadeStart) / inkFadeLen);
  vec3 inkC = mix(ink, col * 0.55, inkFade * far_);           // far ink softens to a darker tone of the surface
  col = mix(col, inkC, e);
  if (nid.a < 254.5 / 255.0) {                                // set (and sky) fade toward the haze with distance
    float hz = hazeK * (1.0 - exp(-max(0.0, z - hazeStart) / hazeLen));
    if (nid.a > 253.5 / 255.0) hz *= skyHaze;                 // the sky card: lighter haze, so the sun and moon keep their glow
    col = mix(col, hazeCol, hz);
  }
  vec2 dv = (uv - glowP) * vec2(aspect, 1.0);
  float g = exp(-dot(dv, dv) / (glowR * glowR));
  col += glowK * g * vec3(1.0, 0.78, 0.38);
  float v = length((uv - 0.5) * vec2(1.0, 1.0));
  col *= 1.0 - vigK * pow(clamp(v * 1.35, 0.0, 1.0), 2.6);
  o = vec4(clamp(col, 0.0, 1.0), 1.0);
}
"""

LENS_FS = """
#version 330
uniform sampler2D srcT; uniform sampler2D depT;
uniform vec2 px; uniform float near; uniform float far; uniform float cInf; uniform float zf;
in vec2 uv; out vec4 o;
float linz(vec2 p){ float z = texture(depT, p).r * 2.0 - 1.0; return 2.0 * near * far / (far + near - z * (far - near)); }
float coc(float z){ return min(cInf, cInf * abs(1.0 - zf / z)); }
void main(){
  float zc = linz(uv); float c0 = coc(zc);
  vec3 acc = texture(srcT, uv).rgb; float wsum = 1.0;
  const int NS = 40;
  for (int i = 0; i < NS; i++) {
    float t = (float(i) + 0.5) / float(NS);
    float r = cInf * sqrt(t);
    float a = float(i) * 2.39996;
    vec2 q = uv + vec2(cos(a), sin(a)) * r * px;
    float zs = linz(q); float cs = coc(zs);
    // a sample behind us only spreads as far as our own blur; one in front spreads by its own
    float reach = zs > zc ? min(cs, c0) : cs;
    float w = smoothstep(r - 1.0, r + 1.0, reach);
    acc += texture(srcT, q).rgb * w; wsum += w;
  }
  o = vec4(acc / wsum, 1.0);
}
"""

# defaults for the v2 look; any key may be overridden per frame through look
LOOK_DEFAULTS = dict(
    paint='modelled',              # 'modelled' (soft light, real lamp fall-off) or 'strict' (Gilded two-value cut)
    texK=1.0,                      # painted patterns strength (0 = plain pigment)
    jitterK=0.10,                  # per-piece tone change
    grimeK=0.16,                   # dirt at the foot of patterned walls
    aoK=0.80, aoR=0.30,            # contact shading strength and radius (metres)
    footK=0.42,                    # contact shadow under standees
    hemiSky=(1.06, 1.05, 1.06), hemiGround=(0.88,0.86,0.92),
    lampSoft=1.0, ringK=0.40,
    ink=hexc('140d0a'), inkRef=2.4, lineW=2.6,
    hazeCol=hexc('3d3346'), hazeK=0.0, hazeStart=3.0, hazeLen=8.0, skyHaze=1.0,
    setSat=1.10, setContrast=1.06, setExpo=1.30, vigK=0.15, paperK=0.7,
    dof=0.0,                       # lens blur radius at infinity, px at 1080 wide (reference: CU 12-16, MS 8-12, wide 0)
    inkMin=0.6,                    # thinnest ink as a share of lineW (far away); 0.35 lets far sets recede
    inkFade=0.0, inkFadeStart=8.0, inkFadeLen=30.0,   # far ink softens toward the surface colour (0 = off)
    bloomK=0.0, bloomT=0.72, bloomWarm=1.0, bloomR=14.0,   # glow around bright warm pixels (candles, fire, lit windows, gold)
    halos=(),                      # practical lights: [(world xyz, radius m, (r,g,b), strength), ...] drawn as soft halos
)

# ---------------------------------------------------------------- the renderer
class Card:
    """A flat 2D picture standing in the set: a character standee, a sky, a sign.
    origin is the world point of the picture's bottom-left; the card is size (w, h) metres."""
    def __init__(self, rgba, origin, right, up, size, unlit=False, card_id=255, normal=(0, 0, 1),
                 shade_tint=(0.80, 0.76, 0.86), casts=True):
        self.rgba = rgba; self.origin = origin; self.right = right; self.up = up; self.size = size
        self.unlit = unlit; self.card_id = card_id; self.normal = normal; self.shade_tint = shade_tint; self.casts = casts

def make_context():
    """A headless OpenGL 3.3 context. EGL on Linux (servers, Modal, no screen); the platform's own
    driver elsewhere (Windows WGL, macOS). HYB_GL_BACKEND=egl or =default forces one."""
    want = os.environ.get('HYB_GL_BACKEND', '').lower()
    tries = []
    if want == 'egl': tries = ['egl']
    elif want == 'default': tries = [None]
    elif sys.platform.startswith('linux'): tries = ['egl', None]
    else: tries = [None, 'egl']
    err = None
    for b in tries:
        try:
            return moderngl.create_standalone_context(require=330, **({'backend': b} if b else {}))
        except Exception as e:
            err = e
    raise RuntimeError(f'no OpenGL 3.3 context ({err}). On Linux without a screen install libegl1 libegl-mesa0 libgl1-mesa-dri.')

class Renderer:
    def __init__(self, w, h, ss=2, shadow_res=4096):
        self.w, self.h, self.ss = w, h, ss
        self.W, self.H = w * ss, h * ss
        self.ctx = make_context()
        ctx = self.ctx
        self.set_prog = ctx.program(vertex_shader=SET_VS, fragment_shader=SET_FS)
        self.card_prog = ctx.program(vertex_shader=CARD_VS, fragment_shader=CARD_FS)
        self.depth_prog = ctx.program(vertex_shader=DEPTH_VS, fragment_shader=DEPTH_FS)
        self.cdepth_prog = ctx.program(vertex_shader=CARD_DEPTH_VS, fragment_shader=CARD_DEPTH_FS)
        self.post_prog = ctx.program(vertex_shader=POST_VS, fragment_shader=POST_FS)
        self.lens_prog = ctx.program(vertex_shader=POST_VS, fragment_shader=LENS_FS)
        self.shadow_res = shadow_res
        self.shadow_tex = ctx.depth_texture((shadow_res, shadow_res))
        self.shadow_tex.filter = (moderngl.NEAREST, moderngl.NEAREST)
        self.shadow_tex.compare_func = ''      # read raw depth (moderngl turns depth compare on by default)
        self.shadow_fbo = ctx.framebuffer(depth_attachment=self.shadow_tex)
        self.col_tex = ctx.texture((self.W, self.H), 4, dtype='f2')
        self.nid_tex = ctx.texture((self.W, self.H), 4, dtype='f2')
        self.dep_tex = ctx.depth_texture((self.W, self.H))
        for t in (self.col_tex, self.nid_tex, self.dep_tex): t.filter = (moderngl.NEAREST, moderngl.NEAREST)
        self.dep_tex.compare_func = ''
        self.gfbo = ctx.framebuffer(color_attachments=[self.col_tex, self.nid_tex], depth_attachment=self.dep_tex)
        self.out_tex = ctx.texture((self.W, self.H), 4)
        self.out_tex.filter = (moderngl.LINEAR, moderngl.LINEAR)
        self.out_fbo = ctx.framebuffer(color_attachments=[self.out_tex])
        self.lens_tex = ctx.texture((self.W, self.H), 4)
        self.lens_fbo = ctx.framebuffer(color_attachments=[self.lens_tex])
        quad = np.array([0, 0, 1, 0, 1, 1, 0, 0, 1, 1, 0, 1], np.float32)
        self.card_vbo = ctx.buffer(quad)
        self.card_vao = ctx.vertex_array(self.card_prog, [(self.card_vbo, '2f', 'in_uv')])
        self.cdepth_vao = ctx.vertex_array(self.cdepth_prog, [(self.card_vbo, '2f', 'in_uv')])
        fs = np.array([-1, -1, 1, -1, 1, 1, -1, -1, 1, 1, -1, 1], np.float32)
        fsb = ctx.buffer(fs)
        self.post_vao = ctx.vertex_array(self.post_prog, [(fsb, '2f', 'in_p')])
        self.lens_vao = ctx.vertex_array(self.lens_prog, [(fsb, '2f', 'in_p')])
        self.tex_cache = {}
        self.set_vao = None

    def load_set(self, verts):
        vbo = self.ctx.buffer(verts.tobytes())
        self.set_vao = self.ctx.vertex_array(self.set_prog, [(vbo, '3f 3f 3f 3f 1f 1f', 'in_pos', 'in_nrm', 'in_fill', 'in_shade', 'in_kind', 'in_id')])
        self.set_depth_vao = self.ctx.vertex_array(self.depth_prog, [(vbo, '3f 3x4 3x4 3x4 1x4 1x4', 'in_pos')])

    def set_dynamic(self, verts):
        """Moving props (a coin in a hand). Same vertex layout as the set; rewritten every frame."""
        data = np.ascontiguousarray(verts, np.float32).tobytes()
        if getattr(self, 'dyn_vbo', None) is None or self.dyn_vbo.size != len(data):
            self.dyn_vbo = self.ctx.buffer(data)
            self.dyn_vao = self.ctx.vertex_array(self.set_prog, [(self.dyn_vbo, '3f 3f 3f 3f 1f 1f', 'in_pos', 'in_nrm', 'in_fill', 'in_shade', 'in_kind', 'in_id')])
            self.dyn_depth_vao = self.ctx.vertex_array(self.depth_prog, [(self.dyn_vbo, '3f 3x4 3x4 3x4 1x4 1x4', 'in_pos')])
        else:
            self.dyn_vbo.write(data)

    def _tex(self, key, rgba):
        h, w = rgba.shape[:2]
        t = self.tex_cache.get(key)
        if t is None or t.size != (w, h):
            t = self.ctx.texture((w, h), 4); t.filter = (moderngl.LINEAR_MIPMAP_LINEAR, moderngl.LINEAR)
            t.repeat_x = t.repeat_y = False
            self.tex_cache[key] = t
        t.write(np.ascontiguousarray(rgba).tobytes()); t.build_mipmaps()
        return t

    @staticmethod
    def _set(prog, name, val):
        if name in prog:
            u = prog[name]
            if isinstance(val, np.ndarray) and val.shape == (4, 4): u.write(glmat(val))
            elif isinstance(val, np.ndarray) and val.shape == (3, 3): u.write(np.asarray(val, np.float32).T.tobytes())
            else: u.value = val

    def render(self, cam, cards, light, look):
        """cam: dict(eye, target, fov, near, far[, focus]). cards: list of Card. light: dict(dir, box, center).
        look: dict of uniforms (lampPos, lampK, lampCol, dimK, glintX, goldLit, coinC, coinR, glow...) plus
        the v2 keys in LOOK_DEFAULTS (paint, texK, aoK, dof, haze...)."""
        ctx = self.ctx
        lk = dict(LOOK_DEFAULTS); lk.update(look)
        aspect = self.W / self.H
        V = look_at(cam['eye'], cam['target'])
        if cam.get('roll'): V = rot_z(float(cam['roll'])) @ V          # camera roll in radians (hybrid.camera)
        P = perspective(cam['fov'], aspect, cam['near'], cam['far'])
        VP = P @ V
        Ld = normalize(light['dir']); bx = light['box']
        LV = look_at(np.asarray(light['center']) + Ld * 20, light['center'], up=(0, 1, 0) if abs(Ld[1]) < 0.95 else (0, 0, 1))
        LVP = ortho(-bx, bx, -bx, bx, 1, 50) @ LV
        # card textures
        texs = [self._tex(i, c.rgba) for i, c in enumerate(cards)]
        # standee feet for the contact shadows
        feet = []
        for c in cards:
            if c.unlit or c.card_id < 255 or len(feet) >= 8: continue
            mid = getattr(c, 'feet', None)
            if mid is None:
                mid = np.asarray(c.origin, float) + np.asarray(c.right, float) * float(c.size[0]) * 0.5
            feet.append((float(mid[0]), float(mid[1]), float(mid[2]), max(0.14, 0.17 * float(c.size[1]))))
        # 1 shadow
        self.shadow_fbo.use(); self.shadow_fbo.clear(depth=1.0)
        ctx.enable(moderngl.DEPTH_TEST); ctx.disable(moderngl.CULL_FACE)
        self._set(self.depth_prog, 'LVP', LVP)
        self.set_depth_vao.render()
        if getattr(self, 'dyn_vbo', None) is not None: self.dyn_depth_vao.render()
        self._set(self.cdepth_prog, 'LVP', LVP)
        for c, t in zip(cards, texs):
            if c.unlit or not c.casts: continue
            t.use(0); self.cdepth_prog['tex'].value = 0
            for k, v in (('origin', c.origin), ('right', c.right), ('up', c.up), ('size', c.size)):
                self._set(self.cdepth_prog, k, tuple(float(x) for x in v))
            self.cdepth_vao.render()
        # 2 main
        self.gfbo.use(); self.gfbo.clear(0.0, 0.0, 0.0, 0.0, depth=1.0)
        self.shadow_tex.use(1)
        common = dict(VP=VP, LVP=LVP, L=tuple(Ld), shadowTexel=1.0 / self.shadow_res, shadowMap=1,
                      eyeP=tuple(float(x) for x in cam['eye']), shineK=0.0)
        big = (1e4, 1e4, 1e4)
        common.update(lampBoxA0=(-1e4, -1e4, -1e4), lampBoxA1=big, lampBoxB0=big, lampBoxB1=big,
                      lampPos=(0.0, 100.0, 0.0), lampK=0.0, lampCol=(1.0, 0.7, 0.4), dimK=1.0,
                      glintX=-5.0, goldLit=0.35, coinC=(0.0, -100.0, 0.0), coinR=0.05)
        for k, v in look.items():
            if k not in LOOK_DEFAULTS: common[k] = v
        common.update(paintMode=0.0 if lk['paint'] == 'strict' else 1.0, texK=float(lk['texK']), jitterK=float(lk['jitterK']),
                      grimeK=float(lk['grimeK']), hemiSky=tuple(lk['hemiSky']), hemiGround=tuple(lk['hemiGround']),
                      lampSoft=float(lk['lampSoft']), ringK=float(lk['ringK']), footK=float(lk['footK']),
                      paperK=float(lk['paperK']), nFeet=len(feet))
        for prog in (self.set_prog, self.card_prog):
            for k, v in common.items():
                if isinstance(v, (list, np.ndarray)) and not (isinstance(v, np.ndarray) and v.ndim == 2):
                    v = tuple(float(x) for x in v)
                self._set(prog, k, v)
        if 'feet' in self.set_prog:
            fa = np.zeros((8, 4), np.float32)
            for i, ft in enumerate(feet): fa[i] = ft
            self.set_prog['feet'].write(fa.tobytes())
        self.set_vao.render()
        if getattr(self, 'dyn_vbo', None) is not None: self.dyn_vao.render()
        for c, t in zip(cards, texs):
            t.use(0); self.card_prog['tex'].value = 0
            for k, v in (('origin', c.origin), ('right', c.right), ('up', c.up), ('size', c.size),
                         ('cardN', c.normal), ('shadeTint', c.shade_tint)):
                self._set(self.card_prog, k, tuple(float(x) for x in v))
            self._set(self.card_prog, 'unlit', 1.0 if c.unlit else 0.0)
            self._set(self.card_prog, 'cardId', float(c.card_id))
            self.card_vao.render()
        # 3 post
        self.out_fbo.use(); ctx.disable(moderngl.DEPTH_TEST)
        self.col_tex.use(0); self.nid_tex.use(1); self.dep_tex.use(2)
        pp = self.post_prog
        pp['colT'].value = 0; pp['nidT'].value = 1; pp['depT'].value = 2
        gp = look.get('glowWorld')
        glow_uv = (0.5, 0.5)
        if gp is not None:
            q = VP @ np.r_[gp, 1.0]; q = q[:3] / q[3]; glow_uv = (q[0] * 0.5 + 0.5, q[1] * 0.5 + 0.5)
        px_scale = self.W / 1080.0          # pixel sizes are given at 1080 wide
        for k, v in dict(px=(1.0 / self.W, 1.0 / self.H), lineW=float(lk['lineW'] * px_scale),
                         near=float(cam['near']), far=float(cam['far']), ink=tuple(lk['ink']),
                         whiteLead=tuple(lk.get('whiteLead', hexc('f4ecd6'))), wlK=float(lk.get('wlK', 0.35)),
                         glowP=tuple(float(x) for x in glow_uv), glowK=float(lk.get('glowK', 0.0)),
                         glowR=float(lk.get('glowR', 0.08)), aspect=aspect, inkRef=float(lk['inkRef']),
                         Vrot=V[:3, :3].copy(), tanHalf=math.tan(math.radians(cam['fov']) / 2),
                         aoK=float(lk['aoK']), aoR=float(lk['aoR']), hazeCol=tuple(lk['hazeCol']),
                         hazeK=float(lk['hazeK']), hazeStart=float(lk['hazeStart']), hazeLen=float(lk['hazeLen']), skyHaze=float(lk.get('skyHaze', 1.0)),
                         setSat=float(lk['setSat']), setContrast=float(lk['setContrast']), setExpo=float(lk['setExpo']),
                         vigK=float(lk['vigK']), inkMin=float(lk['inkMin']), inkFade=float(lk['inkFade']),
                         inkFadeStart=float(lk['inkFadeStart']), inkFadeLen=float(lk['inkFadeLen'])).items():
            self._set(pp, k, v)
        self.post_vao.render()
        fbo = self.out_fbo
        # 4 lens blur
        dof = float(lk['dof'])
        if dof > 0.05:
            self.lens_fbo.use()
            self.out_tex.use(0); self.dep_tex.use(2)
            lp = self.lens_prog
            lp['srcT'].value = 0; lp['depT'].value = 2
            zf = cam.get('focus')
            if zf is None:
                zf = float(np.linalg.norm(np.asarray(cam['target'], float) - np.asarray(cam['eye'], float)))
            for k, v in dict(px=(1.0 / self.W, 1.0 / self.H), near=float(cam['near']), far=float(cam['far']),
                             cInf=dof * px_scale, zf=float(zf)).items():
                self._set(lp, k, v)
            self.lens_vao.render()
            fbo = self.lens_fbo
        a = np.frombuffer(fbo.read(components=3), np.uint8).reshape(self.H, self.W, 3)[::-1]
        if self.ss > 1:
            a = a.reshape(self.h, self.ss, self.w, self.ss, 3).astype(np.float32).mean(axis=(1, 3))
            a = a.astype(np.uint8)
        if float(lk['bloomK']) > 0.0 or lk['halos']:
            a = glow_pass(a, VP, lk)
        return a, VP

def billboard_axes(eye, pos):
    """A standee turns to face the camera about its vertical axis only, so it always stands upright."""
    d = np.asarray(eye, np.float64) - np.asarray(pos, np.float64); d[1] = 0
    n = normalize(d); right = np.cross((0, 1, 0), n)
    return normalize(right), np.array([0.0, 1.0, 0.0]), n

def auto_dof(eye, target, cu=14.0, ms=9.0, fs=3.5):
    """A lens blur radius (px at 1080 wide) from the camera's distance to its target, as the reference
    uses it: close-ups 12-16, medium shots 8-12, full shots a touch, wide shots sharp."""
    d = float(np.linalg.norm(np.asarray(target, float) - np.asarray(eye, float)))
    pts = [(0.6, cu), (1.4, cu), (2.6, ms), (4.2, fs), (6.0, 0.0)]
    if d <= pts[0][0]: return cu
    for (d0, v0), (d1, v1) in zip(pts, pts[1:]):
        if d <= d1: return v0 + (v1 - v0) * (d - d0) / (d1 - d0)
    return 0.0

def set_look(paint=None):
    """The look keys a scene adds for sets v2; HYB_PAINT=strict|modelled picks the paint mode."""
    return dict(paint=paint or os.environ.get('HYB_PAINT', 'modelled'))


def _blur(x, sigma):
    try:
        from scipy.ndimage import gaussian_filter
        return gaussian_filter(x, (sigma, sigma, 0), mode='nearest')
    except ImportError:                                     # a box blur three times is close to a gaussian
        r = max(1, int(sigma))
        for _ in range(3):
            for ax in (0, 1):
                c = np.cumsum(np.pad(x, [(r + 1, r) if i == ax else (0, 0) for i in range(3)], mode='edge'), axis=ax)
                x = (np.take(c, range(2 * r + 1, c.shape[ax]), axis=ax) - np.take(c, range(0, c.shape[ax] - 2 * r - 1), axis=ax)) / (2 * r + 1)
        return x

def glow_pass(img, VP, lk):
    """Bloom and halos on the finished frame (uint8 HxWx3). Bloom spreads light from bright warm pixels
    (candle flames, fire, lit windows, gold catching the sun); halos are soft discs of light around
    practical lights given in world space. Both add light, so they never darken the frame."""
    h, w = img.shape[:2]
    x = img.astype(np.float32) / 255.0
    add = np.zeros_like(x)
    k = float(lk.get('bloomK', 0.0))
    if k > 0.0:
        d = 4
        hh, ww = h // d * d, w // d * d
        small = x[:hh, :ww].reshape(hh // d, d, ww // d, d, 3).mean(axis=(1, 3))
        lum = small @ np.array([0.299, 0.587, 0.114], np.float32)
        t = float(lk.get('bloomT', 0.72))
        m = np.clip((lum - t) / max(1e-3, 1.0 - t), 0, 1)
        if float(lk.get('bloomWarm', 1.0)) > 0.5:          # only warm light blooms, so white clouds and paper stay crisp
            m *= np.clip((small[..., 0] - small[..., 2] - 0.12) / 0.30, 0, 1)
        src = small * m[..., None]
        r = float(lk.get('bloomR', 14.0)) / d * (w / 1080.0)
        b = 0.6 * _blur(src, r * 0.45) + 0.4 * _blur(src, r * 1.4)
        b = np.repeat(np.repeat(b, d, 0), d, 1)
        add[:hh, :ww] += k * b
    for hp in lk.get('halos', ()) or ():
        pos, rad, colr, s = hp
        q = VP @ np.r_[np.asarray(pos, float), 1.0]
        if q[3] <= 0.05: continue
        n = q[:3] / q[3]
        q2 = VP @ np.r_[np.asarray(pos, float) + np.array([0.0, float(rad), 0.0]), 1.0]
        n2 = q2[:3] / q2[3]
        cx, cy = (n[0] * 0.5 + 0.5) * w, (1 - (n[1] * 0.5 + 0.5)) * h
        pr = max(2.0, abs(n2[1] - n[1]) * 0.5 * h)
        x0, x1 = int(max(0, cx - 3 * pr)), int(min(w, cx + 3 * pr))
        y0, y1 = int(max(0, cy - 3 * pr)), int(min(h, cy + 3 * pr))
        if x0 >= x1 or y0 >= y1: continue
        yy, xx = np.mgrid[y0:y1, x0:x1].astype(np.float32)
        g = np.exp(-((xx - cx) ** 2 + (yy - cy) ** 2) / (pr * pr))
        add[y0:y1, x0:x1] += float(s) * g[..., None] * np.asarray(colr, np.float32)
    x = 1.0 - (1.0 - x) * (1.0 - np.clip(add, 0, 1))             # screen blend: light adds without clipping hard
    return (np.clip(x, 0, 1) * 255 + 0.5).astype(np.uint8)
