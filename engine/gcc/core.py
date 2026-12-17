"""Gilded Cosmos Cutout: core drawing engine (story-agnostic).

Everything here is the drawing code behind the house style, lifted from the
original render.py with its behaviour kept: the same inputs give the same pixels.
Stories never edit this file; they import it and write their own shots.

Canvas size: 1920x1080 at 30 fps by default. For a vertical (9:16) film set the
environment variable GCC_CANVAS=1080x1920 (and optionally GCC_FPS) before importing,
or call set_canvas() at the top of the story file, before any drawing.
"""
import math, os, random
import numpy as np
import cairo

# ---------------------------------------------------------------- canvas
def _canvas_from_env():
    w, h = (int(v) for v in os.environ.get('GCC_CANVAS', '1920x1080').lower().split('x'))
    return w, h, int(os.environ.get('GCC_FPS', '30'))

W, H, FPS = _canvas_from_env()

def set_canvas(w=1920, h=1080, fps=30):
    """Change canvas size. Call before drawing; also sets GCC_CANVAS so worker processes match."""
    global W, H, FPS, GRAIN
    W, H, FPS = int(w), int(h), int(fps)
    os.environ['GCC_CANVAS'] = f'{W}x{H}'; os.environ['GCC_FPS'] = str(FPS)
    GRAIN = None

def canvas():
    return W, H, FPS

# ---------------------------------------------------------------- palette (mineral pigments)
def hexc(h):
    h = h.lstrip('#'); return tuple(int(h[i:i+2], 16) / 255 for i in (0, 2, 4))

INK = hexc('2a1a10'); ULTRA = hexc('22379a'); VERM = hexc('c8321f'); VERD = hexc('3f8f7a')
ROSE = hexc('d97a8a'); GOLD = hexc('c99a3e'); VELLUM = hexc('efe2c4')
NIGHT = hexc('121a46'); NIGHT2 = hexc('0c1235'); LAPIS = hexc('1d2b6b'); LAPIS2 = hexc('27398a')
WL = hexc('f4ecd6'); AZURE = hexc('4f86cf'); LILAC = hexc('9c97b3'); BOLE = hexc('7e2a18')
SKIN = hexc('e9b38c'); SAGE = hexc('7d9466'); SAGE_D = hexc('5a6f4b'); HAIR = hexc('3a2414')
PBLUE = hexc('8fa6c4'); PBLUE_D = hexc('6c82a3'); OCHRE = hexc('b8893a'); STONE = hexc('6f6a86')
STONE_D = hexc('514c68'); FLOOR = hexc('15284a'); FLOOR_D = hexc('0f1c38')
PALE_LILAC = hexc('c9c3dc'); PALE_AZURE = hexc('bcd3ef'); PALE_GOLD = hexc('f6e7b8'); AMBER = hexc('f2b04a')
SHADOW = hexc('070b22'); SHADOW_D = hexc('050817')
WL_ = WL  # white lead (alias kept for readability in stories)

# ---------------------------------------------------------------- maths / easing
def lerp(a, b, t): return a + (b - a) * t
def clamp(x, a=0.0, b=1.0): return max(a, min(b, x))
def ease(t): t = clamp(t); return t * t * (3 - 2 * t)
def eio(t): t = clamp(t); return 0.5 - 0.5 * math.cos(math.pi * t)
def prog(f, a, b): return clamp((f - a) / (b - a))
def mix(c1, c2, t): return tuple(lerp(a, b, t) for a, b in zip(c1, c2))
def dark(c, k=0.7): return tuple(x * k for x in c)
def lerp_pt(p, q, t): return (lerp(p[0], q[0], t), lerp(p[1], q[1], t))

# ---------------------------------------------------------------- paths
def smooth_path(ctx, pts, closed=True, tension=1.0):
    n = len(pts)
    if n < 3:
        ctx.move_to(*pts[0]); [ctx.line_to(*p) for p in pts[1:]]; return
    ctx.move_to(*pts[0])
    rng = range(n) if closed else range(n - 1)
    for i in rng:
        p0 = pts[(i - 1) % n] if (closed or i > 0) else pts[i]
        p1 = pts[i]; p2 = pts[(i + 1) % n]
        p3 = pts[(i + 2) % n] if (closed or i + 2 < n) else p2
        c1 = (p1[0] + (p2[0] - p0[0]) / 6 * tension, p1[1] + (p2[1] - p0[1]) / 6 * tension)
        c2 = (p2[0] - (p3[0] - p1[0]) / 6 * tension, p2[1] - (p3[1] - p1[1]) / 6 * tension)
        ctx.curve_to(*c1, *c2, *p2)
    if closed: ctx.close_path()

def blob(cx, cy, rx, ry, n=9, seed=0, jit=0.18):
    r = random.Random(seed); pts = []
    for i in range(n):
        a = 2 * math.pi * i / n + r.uniform(-0.15, 0.15)
        k = 1 + r.uniform(-jit, jit)
        pts.append((cx + math.cos(a) * rx * k, cy + math.sin(a) * ry * k))
    return pts

def poly(ctx, pts):
    ctx.move_to(*pts[0]); [ctx.line_to(*p) for p in pts[1:]]; ctx.close_path()

def shape(ctx, mk, fill, rim=None, rimw=9, ink=INK, lw=3.0, hi=None, hiw=2.0, alpha=1.0):
    """The house pigment recipe: fill + darker rim inside the outline + ink stroke (+ white-lead hiLine).
    mk is a function that builds the path."""
    mk(); ctx.set_source_rgba(*fill, alpha); ctx.fill_preserve()
    if rim:
        ctx.save(); ctx.clip_preserve(); ctx.set_source_rgba(*rim, alpha); ctx.set_line_width(rimw * 2)
        ctx.stroke_preserve(); ctx.restore()
    if hi:
        ctx.save(); ctx.clip_preserve(); ctx.translate(2.5, 3.5); ctx.new_path(); mk()
        ctx.set_source_rgba(*hi, 0.75 * alpha); ctx.set_line_width(hiw); ctx.stroke(); ctx.restore(); mk()
    ctx.set_source_rgba(*ink, alpha); ctx.set_line_width(lw); ctx.set_line_join(cairo.LINE_JOIN_ROUND)
    ctx.stroke()

def dots(ctx, pts, r=2.2, col=WL, a=0.9):
    """White-lead dots / pearls (or punched dots with col=BOLE)."""
    ctx.set_source_rgba(*col, a)
    for p in pts: ctx.arc(p[0], p[1], r, 0, 2 * math.pi); ctx.fill()

def dot_line(p, q, n):
    return [(lerp(p[0], q[0], i / (n - 1)), lerp(p[1], q[1], i / (n - 1))) for i in range(n)]

def ring_pts(c, r, n, phase=0.0):
    return [(c[0] + math.cos(a + phase) * r, c[1] + math.sin(a + phase) * r)
            for a in np.linspace(0, 2 * math.pi, n, endpoint=False)]

def capsule(ctx, p, q, r):
    a = math.atan2(q[1] - p[1], q[0] - p[0])
    ctx.new_path(); ctx.arc(q[0], q[1], r, a - math.pi / 2, a + math.pi / 2)
    ctx.arc(p[0], p[1], r, a + math.pi / 2, a + 3 * math.pi / 2); ctx.close_path()

def ellipse(ctx, cx, cy, rx, ry):
    ctx.new_path(); ctx.save(); ctx.translate(cx, cy); ctx.scale(rx, ry); ctx.arc(0, 0, 1, 0, 2 * math.pi); ctx.restore()

def limb(base, a1, l1, a2, l2):
    e = (base[0] + math.cos(a1) * l1, base[1] + math.sin(a1) * l1)
    h = (e[0] + math.cos(a1 + a2) * l2, e[1] + math.sin(a1 + a2) * l2)
    return e, h

# ---------------------------------------------------------------- gold leaf
GOLD_DARK = (0.36, 0.25, 0.10); GOLD_TOP = (0.99, 0.86, 0.52)

def gold_leaf(ctx, clip_mk, bbox, light_fn, seed=1, sq=20, evenodd_mk=None):
    """Leaf squares on red bole inside clip_mk's path; each square brightens only where
    light_fn(x, y, tilt) -> 0..1 says. Dark and warm until light rakes it."""
    x0, y0, x1, y1 = bbox
    ctx.save(); clip_mk(); ctx.clip()
    if evenodd_mk:
        ctx.set_fill_rule(cairo.FILL_RULE_EVEN_ODD); evenodd_mk(); ctx.clip()
        ctx.set_fill_rule(cairo.FILL_RULE_WINDING)
    ctx.set_source_rgb(*BOLE); ctx.paint()
    r = random.Random(seed)
    gx0 = math.floor(x0 / sq) * sq; gy0 = math.floor(y0 / sq) * sq
    y = gy0; row = 0
    while y < y1 + sq:
        x = gx0 + (sq / 2 if row % 2 else 0) - sq
        while x < x1 + sq:
            tilt = r.uniform(0, 1); jx = r.uniform(-1.2, 1.2); jy = r.uniform(-1.2, 1.2)
            L = light_fn(x + sq / 2, y + sq / 2, tilt)
            k = clamp(0.18 + 0.12 * tilt + L * (0.45 + 0.55 * tilt), 0, 1.0)
            c = mix(GOLD_DARK, GOLD, clamp(k * 1.6)) if k < 0.62 else mix(GOLD, GOLD_TOP, clamp((k - 0.62) / 0.38))
            ctx.set_source_rgb(*c)
            ctx.rectangle(x + 0.8 + jx, y + 0.8 + jy, sq - 1.0, sq - 1.0); ctx.fill()
            if L > 0.35 and tilt > 0.82:   # punched speck flash
                ctx.set_source_rgba(1, 0.97, 0.85, clamp(L - 0.3)); ctx.arc(x + sq / 2, y + sq / 2, 2.2, 0, 6.3); ctx.fill()
            x += sq
        y += sq; row += 1
    ctx.restore()

# --- light functions for gold_leaf: all return f(x, y, tilt) -> 0..1
def no_light(x, y, t): return 0.0

def const_light(v):
    return lambda x, y, t: v

def shimmer_light(f, base=0.03, amp=0.03, speed=0.07, freq=0.03):
    """Faint living shimmer (day seeping round an edge)."""
    return lambda x, y, t: base + amp * math.sin(f * speed + x * freq)

def rake(x, y, cx, cy=0.0, slant=0.4, width=30):
    """A slanted band of light centred on x=cx (moves as cx moves). Returns 0..1."""
    return math.exp(-((x - cx + (y - cy) * slant) / width) ** 2)

def touch_light(touch, tt, base_fn=None, speed=700, spread=0.35, gain=0.62, wave_w=60, wave_a=0.5):
    """'The touch': squares light in turn outward from a point, tt seconds after contact."""
    base_fn = base_fn or (lambda x, y, t: 0.04)
    def fn(x, y, tilt):
        base = base_fn(x, y, tilt)
        if tt <= 0: return base
        d = math.hypot(x - touch[0], y - touch[1])
        arrive = d / speed + tilt * spread
        lit = clamp((tt - arrive) * 3)
        wave = math.exp(-((tt * speed - d) / wave_w) ** 2) * wave_a
        return clamp(base + gain * lit + wave, 0, 1.0)
    return fn

# ---------------------------------------------------------------- paper grain (fixed, screen space)
def make_grain():
    rng = np.random.default_rng(7)
    g = rng.normal(0, 1, (H, W)).astype(np.float32)
    small = rng.normal(0, 1, (H // 24 + 2, W // 24 + 2)).astype(np.float32)
    mott = np.kron(small, np.ones((24, 24), np.float32))[:H, :W]
    k = np.ones(5, np.float32) / 5
    mott = np.apply_along_axis(lambda m: np.convolve(m, k, 'same'), 1, mott)
    mott = np.apply_along_axis(lambda m: np.convolve(m, k, 'same'), 0, mott)
    grain = 0.035 * g + 0.03 * mott
    surf = cairo.ImageSurface(cairo.FORMAT_A8, W, H); c = cairo.Context(surf)
    r = random.Random(3)
    for _ in range(int(2600 * W * H / (1920 * 1080))):
        x, y = r.uniform(0, W), r.uniform(0, H); a = r.uniform(0, math.pi); l = r.uniform(6, 22)
        c.set_source_rgba(0, 0, 0, r.uniform(0.25, 0.6)); c.set_line_width(0.8)
        c.move_to(x, y); c.curve_to(x + math.cos(a) * l * .3, y + math.sin(a) * l * .3 + 2,
                                    x + math.cos(a) * l * .7, y + math.sin(a) * l * .7 - 2,
                                    x + math.cos(a) * l, y + math.sin(a) * l); c.stroke()
    surf.flush()
    fib = np.frombuffer(surf.get_data(), np.uint8).reshape(H, surf.get_stride())[:, :W].astype(np.float32) / 255
    return (1.0 + grain - 0.05 * fib)[..., None]

GRAIN = None

def init():
    """Build the fixed paper grain once per process."""
    global GRAIN
    if GRAIN is None or GRAIN.shape[:2] != (H, W): GRAIN = make_grain()

# ---------------------------------------------------------------- fonts / text
FELL = 'IM FELL English'; UNC = 'Uncial Antiqua'; SANS = 'DejaVu Sans'

def text_w(ctx, s, font, size):
    ctx.select_font_face(font); ctx.set_font_size(size); return ctx.text_extents(s)

def draw_scroll(ctx, f, lines, span=None, cx=None, cy=None, w=None, h=78, font=FELL, size=46,
                open_frames=12, close_frames=10, ink=INK, nib=VERM):
    """In-world speech scroll (vellum banderole, bottom centre, fixed size, pen wipe).
    lines: [(start_frame, end_frame, text), ...]. span: (first, last) frame the scroll is up;
    default runs from the first line's start to 4 frames after the last line's end."""
    if not lines: return
    span = span or (lines[0][0], lines[-1][1] + 4)
    cx = W / 2 if cx is None else cx
    if cy is None:   # 16:9 bottom centre; 9:16 higher, clear of the app buttons and caption area
        cy = H - 122 if W >= H else round(H * 0.70)
    w = min(1360, W - 160) if w is None else w
    cur = None
    for a, b, s in lines:
        if a <= f <= b: cur = (a, b, s)
    if not (span[0] <= f <= span[1]): return
    open_k = eio(prog(f, span[0], span[0] + open_frames)) * (1 - eio(prog(f, span[1] - close_frames, span[1])))
    hw = 40 + (w / 2 - 40) * open_k
    def body():
        ctx.move_to(cx - hw, cy - h / 2)
        ctx.curve_to(cx - hw / 3, cy - h / 2 - 8, cx + hw / 3, cy - h / 2 + 8, cx + hw, cy - h / 2)
        ctx.line_to(cx + hw, cy + h / 2)
        ctx.curve_to(cx + hw / 3, cy + h / 2 + 8, cx - hw / 3, cy + h / 2 - 8, cx - hw, cy + h / 2)
        ctx.close_path()
    for sgn in (-1, 1):   # folded tails behind
        ex = cx + sgn * hw
        def tail(ex=ex, sgn=sgn):
            ctx.move_to(ex - sgn * 6, cy - h / 2 + 12); ctx.line_to(ex + sgn * 52, cy - h / 2 + 18)
            ctx.line_to(ex + sgn * 34, cy + 4); ctx.line_to(ex + sgn * 56, cy + h / 2 + 14)
            ctx.line_to(ex - sgn * 6, cy + h / 2 + 8); ctx.close_path()
        shape(ctx, tail, dark(VELLUM, 0.78), rim=dark(VELLUM, 0.62), rimw=5, lw=2.6)
    shape(ctx, body, VELLUM, rim=dark(VELLUM, 0.86), rimw=6, lw=2.8)
    for sgn in (-1, 1):   # rolled ends
        ex = cx + sgn * hw
        shape(ctx, lambda ex=ex: (ctx.new_path(), ctx.save(), ctx.translate(ex, cy), ctx.scale(0.42, 1),
                                  ctx.arc(0, 0, h / 2 + 6, 0, 2 * math.pi), ctx.restore()),
              dark(VELLUM, 0.9), rim=dark(VELLUM, 0.7), rimw=4, lw=2.6)
    dots(ctx, [(cx + i * 22, cy - h / 2 + 7) for i in range(-int(hw / 22) + 2, int(hw / 22) - 1)], r=1.3, col=BOLE, a=0.55)
    if cur and open_k > 0.95:
        a, b, s = cur
        ext = text_w(ctx, s, font, size)
        while ext.width > w - 150 and size > 30:   # long line: shrink to fit (use captions.fit_to_scroll to split instead)
            size -= 2; ext = text_w(ctx, s, font, size)
        tx = cx - ext.width / 2 - ext.x_bearing; ty = cy + 14
        wipe = eio(prog(f, a + 2, a + 2 + max(10, len(s) * 0.38)))
        fade_out = 1 - prog(f, b - 5, b)
        ctx.save(); ctx.rectangle(tx - 10, cy - h, (ext.width + 20) * wipe, 2 * h); ctx.clip()
        ctx.move_to(tx, ty); ctx.set_source_rgba(*ink, fade_out); ctx.show_text(s); ctx.restore()
        if 0 < wipe < 1:   # pen nib
            px = tx - 10 + (ext.width + 20) * wipe
            ctx.set_source_rgba(*nib, 0.9); ctx.move_to(px, cy - 22); ctx.line_to(px + 6, cy - 2); ctx.line_to(px - 2, cy + 2)
            ctx.close_path(); ctx.fill()

def law_label(ctx, title, subtitle=None, alpha=1.0, cx=None, y=120):
    """Cosmos-dial label: one short phrase in the upper safe zone, geometric sans; clear it before the cut."""
    if alpha <= 0: return
    cx = W / 2 if cx is None else cx
    ctx.select_font_face(SANS, cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD); ctx.set_font_size(40)
    e = ctx.text_extents(title)
    ctx.set_source_rgba(*WL, alpha); ctx.move_to(cx - e.width / 2, y); ctx.show_text(title)
    if subtitle:
        ctx.set_font_size(26); e2 = ctx.text_extents(subtitle)
        ctx.set_source_rgba(*PALE_GOLD, alpha); ctx.move_to(cx - e2.width / 2, y + 42); ctx.show_text(subtitle)

def band_label(ctx, text, x, y, alpha=1.0, size=26):
    """Small sans label centred under a diagram item (x is the centre)."""
    ctx.select_font_face(SANS, cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD); ctx.set_font_size(size)
    e = ctx.text_extents(text); ctx.set_source_rgba(*WL, alpha)
    ctx.move_to(x - e.width / 2, y); ctx.show_text(text)

# ---------------------------------------------------------------- layered camera
class Cam:
    """Virtual multiplane camera. apply(ctx, par): par<1 far layers, 1 mid, >1 foreground."""
    def __init__(self, cx=0, cy=0, z=1.0): self.cx, self.cy, self.z = cx, cy, z
    def apply(self, ctx, par=1.0):
        ctx.translate(W / 2, H / 2); z = 1 + (self.z - 1) * par
        ctx.scale(z, z); ctx.translate(-W / 2 - self.cx * par, -H / 2 - self.cy * par)

class StageCam(Cam):
    """A Cam for sets drawn once on a fixed design stage (default 1920x1080) and framed for any canvas.
    fit='cover' fills the canvas (a 9:16 frame shows a tall slice of the stage, so keep the action near
    the focus); fit='contain' shows the whole stage width. On a 1920x1080 canvas it equals Cam exactly.
        cam = StageCam(cx=pan_x, cy=pan_y, z=zoom)   # cx, cy, z mean the same as Cam's
        ctx.save(); cam.apply(ctx, 0.7); draw_far(); ctx.restore()"""
    def __init__(self, cx=0, cy=0, z=1.0, stage=(1920, 1080), fit='cover'):
        super().__init__(cx, cy, z); self.sw, self.sh = stage; self.fit = fit
    def scale(self):
        k = (max if self.fit == 'cover' else min)(W / self.sw, H / self.sh)
        return k
    def apply(self, ctx, par=1.0):
        k = self.scale(); z = 1 + (self.z - 1) * par
        ctx.translate(W / 2, H / 2); ctx.scale(k * z, k * z)
        ctx.translate(-self.sw / 2 - self.cx * par, -self.sh / 2 - self.cy * par)
    def to_screen(self, p, par=1.0):
        """Stage point -> canvas pixel (for screen-space effects placed on a stage object)."""
        k = self.scale() * (1 + (self.z - 1) * par)
        return (W / 2 + (p[0] - self.sw / 2 - self.cx * par) * k, H / 2 + (p[1] - self.sh / 2 - self.cy * par) * k)

def is_vertical(): return H > W

def zoom_about(ctx, c, z):
    """Scale the whole picture about a point (log zooms, push-ins, 'into the material')."""
    ctx.translate(*c); ctx.scale(z, z); ctx.translate(-c[0], -c[1])

def log_zoom(k, z_to):
    """Perceptually even zoom factor: k in 0..1 goes 1 -> z_to."""
    return math.exp(math.log(z_to) * k)

# ---------------------------------------------------------------- scenery helpers (generic layouts)
DEFAULT_MASSES = [(-200, 300, 420, 520), (700, 120, 700, 330), (1300, 80, 600, 300),
                  (2050, 260, 500, 560), (1050, 560, 500, 260), (1800, 640, 420, 230)]

def backdrop(ctx, ground=NIGHT2, masses=DEFAULT_MASSES, seed=10, fills=(NIGHT, LAPIS), rim=NIGHT2, rimw=14, lw=3.2,
             hi=LAPIS2, hiw=2.5, n=11, jit=0.14, dot_r=1.8, dot_a=0.35):
    """Deep ultramarine ground with great flat masses (rock, cloud, hill). Paint first."""
    if ground: ctx.set_source_rgb(*ground); ctx.paint()
    for i, (cx, cy, rx, ry) in enumerate(masses):
        pts = blob(cx, cy, rx, ry, n, seed=seed + i, jit=jit)
        shape(ctx, lambda pts=pts: smooth_path(ctx, pts), fills[i % 2], rim=rim, rimw=rimw, lw=lw, hi=hi, hiw=hiw)
        dots(ctx, [pts[j] for j in range(len(pts)) if j % 2 == 0], r=dot_r, col=WL, a=dot_a)

def gold_opening(ctx, pts, light, seed=42, sq=20, ink_w=4):
    """An opening (door, cave mouth, window, sky gap) filled with gold ground: day = lit gold."""
    xs = [p[0] for p in pts]; ys = [p[1] for p in pts]
    bbox = (min(xs) - 10, min(ys) - 10, max(xs) + 10, max(ys) + 10)
    gold_leaf(ctx, lambda: smooth_path(ctx, pts), bbox, light, seed=seed, sq=sq)
    ctx.set_source_rgb(*INK); ctx.set_line_width(ink_w); smooth_path(ctx, pts); ctx.stroke()

DEFAULT_GROUND = [(-500, 1300), (-500, 790), (100, 770), (500, 800), (900, 780), (1400, 805), (1900, 770), (2500, 800), (2500, 1300)]
DEFAULT_STONES = [(650, 880), (1250, 900), (1700, 860), (300, 900)]

def ground(ctx, pts=DEFAULT_GROUND, stones=DEFAULT_STONES, fill=FLOOR, rim=FLOOR_D, seed=60, dot_y=790,
           dot_span=(-400, 2400, 46)):
    """Flat ground band with flat stones and a white-lead dot seam."""
    shape(ctx, lambda: smooth_path(ctx, pts, closed=True, tension=0.6), fill, rim=rim, rimw=12, lw=3.4, hi=LAPIS2, hiw=2.5)
    for i, (x, y) in enumerate(stones):
        p = blob(x, y, 70, 18, 7, seed=seed + i, jit=0.2)
        shape(ctx, lambda p=p: smooth_path(ctx, p), rim, lw=2.4)
    if dot_y is not None:
        dots(ctx, [(x, dot_y + 6 * math.sin(x * 0.01)) for x in range(*dot_span)], r=1.6, a=0.4)

def platform(ctx, cx, cy, rx, ry, seed=33, n=9, jit=0.12, fill=FLOOR, rim=FLOOR_D):
    """A flat ledge / island a figure can stand on (scale anchor in diagram shots)."""
    p = blob(cx, cy, rx, ry, n, seed=seed, jit=jit)
    shape(ctx, lambda: smooth_path(ctx, p), fill, rim=rim, rimw=10, lw=3.2, hi=LAPIS2, hiw=2)

DEFAULT_SPIRES = [(-120, 300, 200), (300, 170, 110), (760, 120, 90), (1180, 220, 140), (1640, 150, 100), (2050, 320, 230)]
DEFAULT_MOUNDS = [(-160, 1080, 420, 190), (2150, 1100, 460, 220)]

def foreground(ctx, spires=DEFAULT_SPIRES, mounds=DEFAULT_MOUNDS, fill=SHADOW, rim=SHADOW_D, seed=90):
    """Dark foreground cut layer: hanging spires (x, length, half-width) from the top edge and
    corner mounds. Draw under cam.apply(ctx, 1.45) for parallax; also a good wipe layer."""
    for (x, l, w) in spires:
        def st(x=x, l=l, w=w):
            ctx.new_path(); ctx.move_to(x - w, -20); ctx.curve_to(x - w * .4, l * .4, x - w * .15, l * .8, x, l)
            ctx.curve_to(x + w * .2, l * .75, x + w * .5, l * .35, x + w, -20); ctx.close_path()
        shape(ctx, st, fill, rim=rim, rimw=8, lw=3, hi=LAPIS2, hiw=2)
    for i, (cx, cy, rx, ry) in enumerate(mounds):
        p = blob(cx, cy, rx, ry, 10, seed=seed + i, jit=0.15)
        shape(ctx, lambda p=p: smooth_path(ctx, p), fill, lw=3, hi=LAPIS2, hiw=2)

def standing_stone(ctx, pts, shade_pts, marks=(), dot_idx=(), fill=STONE, rim=STONE_D, hi=LILAC):
    """A big flat stone / boulder / block with a second cut shade shape and old scratches."""
    shape(ctx, lambda: smooth_path(ctx, pts), fill, rim=rim, rimw=18, lw=4, hi=hi, hiw=3)
    ctx.save(); smooth_path(ctx, pts); ctx.clip()
    smooth_path(ctx, shade_pts); ctx.set_source_rgb(*rim); ctx.fill(); ctx.restore()
    ctx.set_source_rgb(*INK); ctx.set_line_width(4); smooth_path(ctx, pts); ctx.stroke()
    if dot_idx: dots(ctx, [pts[i] for i in dot_idx], r=2.4, a=0.6)
    ctx.set_line_width(2.4); ctx.set_source_rgb(*INK)
    for m in marks:
        ctx.move_to(*m[0]); [ctx.line_to(*p) for p in m[1:]]; ctx.stroke()

def crack_seam(ctx, crack, k):
    """A crack drawing itself on along a polyline: glowing gold seam, then ink."""
    segs = len(crack) - 1; tot = k * segs
    ctx.set_line_join(cairo.LINE_JOIN_ROUND)
    for wdt, col in ((10, GOLD_TOP), (3.5, INK)):
        ctx.set_source_rgb(*col); ctx.set_line_width(wdt); ctx.move_to(*crack[0])
        for i in range(segs):
            kk = clamp(tot - i)
            if kk <= 0: break
            p, q = crack[i], crack[i + 1]; ctx.line_to(lerp(p[0], q[0], kk), lerp(p[1], q[1], kk))
        ctx.stroke()

def split_along(ctx, draw_fn, crack, split, extent=(-100, -100, 700, 1200),
                top=(-300, -70, -0.3, (290, 560)), bottom=(140, 120, 0.22, (300, 640))):
    """Break any drawing in two along a crack polyline (left to right) and push the halves apart.
    top/bottom: (dx, dy, rotation, pivot) at split=1."""
    x0, y0, x1, y1 = extent
    t_reg = [(x0, y0), (x1, y0), (x1, crack[-1][1])] + crack[::-1] + [(x0, crack[0][1])]
    b_reg = [(x0, y1), (x1, y1), (x1, crack[-1][1])] + crack[::-1] + [(x0, crack[0][1])]
    e = eio(split)
    for reg, (dx, dy, rot, piv) in ((t_reg, top), (b_reg, bottom)):
        ctx.save(); ctx.translate(piv[0] + dx * e, piv[1] + dy * e); ctx.rotate(rot * e); ctx.translate(-piv[0], -piv[1])
        poly(ctx, reg); ctx.clip(); draw_fn()
        ctx.set_source_rgb(*INK); ctx.set_line_width(4.5); ctx.move_to(*crack[0]); [ctx.line_to(*p) for p in crack[1:]]; ctx.stroke()
        ctx.restore()

def light_shaft(ctx, pts, a, col=(1.0, 0.78, 0.38)):
    """Daylight falling in as a flat pale-gold shape (lit gold, never a bleached sky)."""
    if a <= 0: return
    ctx.new_path(); poly(ctx, pts)
    ctx.set_source_rgba(*col, 0.45 * a); ctx.fill_preserve(); ctx.set_source_rgba(*INK, 0.5 * a); ctx.set_line_width(2); ctx.stroke()

# ---------------------------------------------------------------- gilded objects
def quatrefoil_path(ctx, cx, cy, R):
    ctx.new_path()
    for dx, dy in ((0, -1), (1, 0), (0, 1), (-1, 0)):
        ctx.move_to(cx + dx * R * 0.5 + R * 0.5, cy + dy * R * 0.5)
        ctx.arc(cx + dx * R * 0.5, cy + dy * R * 0.5, R * 0.5, 0, 2 * math.pi)
    ctx.move_to(cx + R * 0.62, cy); ctx.arc(cx, cy, R * 0.62, 0, 2 * math.pi)

def jewel_roundel(ctx, cx, cy, R, light, glow=0.0, core_k=0.0, seed=5, sq=None,
                  setting=STONE_D, core_from=LAPIS, core_to=ULTRA, star_from=AZURE, star_to=PALE_AZURE):
    """Gold-leaf quatrefoil in a stone setting with a jewel core (azure star) that glows when woken.
    Use for relics, seals, lamps, holy cards, chapter frames."""
    sq = sq or max(8, R / 9)
    shape(ctx, lambda: quatrefoil_path(ctx, cx, cy, R * 1.18), setting, rim=dark(setting, .7), rimw=R * 0.06, lw=3)
    dots(ctx, [(cx + math.cos(a) * R * 1.36, cy + math.sin(a) * R * 1.36) for a in np.linspace(0, 2 * math.pi, 28, endpoint=False)],
         r=max(1.5, R * 0.02), a=0.5)
    gold_leaf(ctx, lambda: quatrefoil_path(ctx, cx, cy, R), (cx - R * 1.1, cy - R * 1.1, cx + R * 1.1, cy + R * 1.1), light, seed=seed, sq=sq,
              evenodd_mk=lambda: (ctx.new_path(), ctx.rectangle(cx - 2 * R, cy - 2 * R, 4 * R, 4 * R), ctx.new_sub_path(),
                                  ctx.arc(cx, cy, R * 0.45, 0, 6.3)))
    ctx.set_source_rgb(*INK); ctx.set_line_width(max(2.5, R * 0.03)); quatrefoil_path(ctx, cx, cy, R); ctx.stroke()
    dots(ctx, [(cx + math.cos(a) * R * 0.53, cy + math.sin(a) * R * 0.53) for a in np.linspace(0, 2 * math.pi, 24, endpoint=False)],
         r=max(1.2, R * 0.014), col=BOLE, a=0.8)
    cr = R * 0.45
    shape(ctx, lambda: (ctx.new_path(), ctx.arc(cx, cy, cr, 0, 6.3)), mix(core_from, core_to, core_k), rim=NIGHT2, rimw=cr * 0.1, lw=max(2.5, R * .03))
    ctx.save(); ctx.arc(cx, cy, cr, 0, 6.3); ctx.clip()
    star = []
    for i in range(16):
        a = i * math.pi / 8 - math.pi / 2; rr = cr * (0.78 if i % 2 == 0 else 0.34)
        star.append((cx + math.cos(a) * rr, cy + math.sin(a) * rr))
    shape(ctx, lambda: poly(ctx, star), mix(star_from, star_to, core_k), lw=max(2, R * .022), hi=WL)
    if glow > 0:
        g = cairo.RadialGradient(cx, cy, 0, cx, cy, cr)
        g.add_color_stop_rgba(0, 1, 0.97, 0.86, 0.85 * glow); g.add_color_stop_rgba(1, 1, 0.9, 0.6, 0)
        ctx.set_source(g); ctx.paint()
    ctx.restore()
    dots(ctx, [(cx + math.cos(a) * cr * 0.9, cy + math.sin(a) * cr * 0.9) for a in np.linspace(0, 2 * math.pi, 18, endpoint=False)],
         r=max(1.2, R * 0.014), a=0.85)

def faceted_seal(ctx, c, lit, f, phase=0, R=168, R_in=128, hex_r=122,
                 facets=(AZURE, LAPIS2, ULTRA, PALE_AZURE, AZURE, LAPIS2)):
    """Cosmos-dial law object: a faceted jewel in a gold-leaf ring. lit 0..1 wakes the ring and core;
    phase (int) rotates the facet colours (e.g. (f - shot_start) // 12)."""
    def seal_light(x, y, tilt): return 0.15 + 0.5 * lit * (0.5 + 0.5 * math.sin(f * 0.12 + x * 0.04 + tilt * 3))
    gold_leaf(ctx, lambda: (ctx.new_path(), ctx.arc(*c, R, 0, 6.3)), (c[0] - R - 2, c[1] - R - 2, c[0] + R + 2, c[1] + R + 2),
              seal_light, seed=3, sq=18, evenodd_mk=lambda: (ctx.new_path(), ctx.rectangle(c[0] - 2 * R, c[1] - 2 * R, 4 * R, 4 * R),
                                                             ctx.new_sub_path(), ctx.arc(*c, R_in, 0, 6.3)))
    ctx.set_source_rgb(*INK); ctx.set_line_width(3.5); ctx.arc(*c, R, 0, 6.3); ctx.stroke(); ctx.arc(*c, R_in, 0, 6.3); ctx.stroke()
    hexp = [(c[0] + math.cos(a) * hex_r, c[1] + math.sin(a) * hex_r) for a in np.arange(6) * math.pi / 3 + math.pi / 6]
    shape(ctx, lambda: poly(ctx, hexp), ULTRA, lw=3)
    for i in range(6):
        p, q = hexp[i], hexp[(i + 1) % 6]
        ctx.move_to(*c); ctx.line_to(*p); ctx.line_to(*q); ctx.close_path(); ctx.set_source_rgb(*facets[(i + phase) % 6]); ctx.fill_preserve()
        ctx.set_source_rgb(*INK); ctx.set_line_width(2.2); ctx.stroke()
    g = cairo.RadialGradient(*c, 0, *c, hex_r * 90 / 122); g.add_color_stop_rgba(0, 1, .97, .88, .8 * lit); g.add_color_stop_rgba(1, 1, .9, .6, 0)
    ctx.set_source(g); ctx.arc(*c, hex_r * 90 / 122, 0, 6.3); ctx.fill()
    dots(ctx, [(c[0] + math.cos(a) * (R - 20), c[1] + math.sin(a) * (R - 20)) for a in np.linspace(0, 6.28, 30, endpoint=False)], r=2, col=BOLE, a=.8)

def diagram_rings(ctx, c, radii=(200, 300, 430, 600), col=LAPIS2):
    """Law-diagram rings with white-lead pearls on deep ground."""
    for i, r in enumerate(radii):
        ctx.set_source_rgba(*col, 0.9); ctx.set_line_width(14 if i == 0 else 3); ctx.arc(*c, r, 0, 6.3); ctx.stroke()
        dots(ctx, [(c[0] + math.cos(a + i) * r, c[1] + math.sin(a + i) * r) for a in np.linspace(0, 6.28, 36 + 12 * i, endpoint=False)], r=1.6, a=0.35)

# ---------------------------------------------------------------- the touch / magic diagrams
def touch_rings(ctx, touch, tt, n=5, gap=0.22, speed=900, fade=1500):
    """Gold + ink rings spreading from a touch, tt seconds after contact."""
    if tt <= 0: return
    for k in range(n):
        rr = (tt - k * gap) * speed
        if rr <= 0: continue
        a = clamp(1 - rr / fade)
        ctx.set_source_rgba(*GOLD_TOP, 0.55 * a); ctx.set_line_width(7); ctx.arc(*touch, rr, 0, 6.3); ctx.stroke()
        ctx.set_source_rgba(*INK, 0.5 * a); ctx.set_line_width(1.6); ctx.arc(*touch, rr + 5, 0, 6.3); ctx.stroke()
        dots(ctx, [(touch[0] + math.cos(q) * (rr - 8), touch[1] + math.sin(q) * (rr - 8)) for q in np.linspace(0, 6.28, 40, endpoint=False)], r=2, a=0.6 * a)

def spark(ctx, pt, s):
    """Contact spark, s = 1 at contact fading to 0."""
    if s <= 0: return
    ctx.save(); ctx.translate(*pt)
    for i in range(8):
        a = i * math.pi / 4 + 0.2; l = 30 + 70 * s * (1.4 if i % 2 else 1)
        ctx.move_to(0, 0); ctx.line_to(math.cos(a) * l, math.sin(a) * l)
    ctx.set_source_rgba(1, 0.95, 0.75, s); ctx.set_line_width(5); ctx.stroke()
    ctx.restore()

def strike_rings(ctx, pt, rr, n=3, gap=40, fade=400):
    """Gold rings where a beam strikes; rr grows with time."""
    for k in range(n):
        r2 = rr - k * gap
        if r2 > 0:
            ctx.set_source_rgba(*GOLD_TOP, clamp(1 - r2 / fade) * 0.8); ctx.set_line_width(5); ctx.arc(*pt, r2, 0, 6.3); ctx.stroke()

def giant_hand(ctx, tip, ang, sleeve=SAGE, sleeve_rim=SAGE_D, skin=SKIN, cuff=VERM, sleeve_len=400):
    """Close-up cutout arm reaching in: sleeve, cuff and hand, fingertip at tip, pointing along ang."""
    elbow = (tip[0] - math.cos(ang) * 330, tip[1] - math.sin(ang) * 330)
    wrist = (tip[0] - math.cos(ang) * 70, tip[1] - math.sin(ang) * 70)
    shape(ctx, lambda: capsule(ctx, (elbow[0] - sleeve_len * math.cos(ang), elbow[1] - sleeve_len * math.sin(ang)), wrist, 58),
          sleeve, rim=sleeve_rim, rimw=12, lw=4, hi=WL, hiw=3)
    shape(ctx, lambda: (ctx.new_path(), ctx.save(), ctx.translate(*wrist), ctx.rotate(ang),
                        ctx.move_to(-10, -40), ctx.curve_to(30, -50, 60, -24, 70, -6), ctx.curve_to(74, 4, 64, 8, 56, 4),
                        ctx.curve_to(40, 20, 10, 46, -10, 40), ctx.close_path(), ctx.restore()), skin, rim=dark(skin, .86), rimw=8, lw=3.5)
    shape(ctx, lambda: (ctx.new_path(), ctx.save(), ctx.translate(wrist[0] - math.cos(ang) * 8, wrist[1] - math.sin(ang) * 8), ctx.rotate(ang),
                        ctx.rectangle(-22, -60, 26, 120), ctx.restore()), cuff, rim=dark(cuff, .75), rimw=5, lw=3)

def light_beam(ctx, start, end, k, w0=8, w1=22, col=PALE_GOLD):
    """Pale white-gold beam building from start toward end (k 0..1)."""
    if k <= 0: return
    hx, hy = start; ex = lerp(hx, end[0], k); ey = lerp(hy, end[1], k)
    def beam():
        ctx.new_path(); ctx.move_to(hx, hy - w0); ctx.line_to(ex, ey - w1); ctx.line_to(ex, ey + w1); ctx.line_to(hx, hy + w0); ctx.close_path()
    shape(ctx, beam, col, lw=2.4)
    ctx.set_source_rgb(*WL); ctx.set_line_width(4); ctx.move_to(hx, hy); ctx.line_to(ex, ey); ctx.stroke()

def spectrum_bands(ctx, origin, bands, ks, f, x_end=1700, spread_in=14, spread_out=26, half_w=34,
                   pulse_start=None, pulse_period=40):
    """Catch spectrum: power enters at origin and splits into flat labelled bands.
    bands: [(colour, y_end), ...]; ks: per-band progress 0..1. Returns end points for labels.
    pulse_start: frame from which white-lead pulses travel down the bands (drawn 10 frames later)."""
    ox, oy = origin; n = len(bands); ends = []
    for i, (col, yend) in enumerate(bands):
        k = ks[i]; c = i - (n - 1) / 2
        ends.append((x_end, yend))
        if k <= 0: continue
        xe = lerp(ox, x_end, k); ye = lerp(oy + c * spread_in, yend, k)
        y0 = oy + c * spread_out
        def band(xe=xe, ye=ye, y0=y0):
            ctx.new_path(); ctx.move_to(ox - 20, y0 - 12); ctx.line_to(xe, ye - half_w); ctx.line_to(xe, ye + half_w); ctx.line_to(ox - 20, y0 + 12); ctx.close_path()
        shape(ctx, band, col, rim=dark(col, 0.8), rimw=6, lw=3, hi=WL)
        if pulse_start is not None and f > pulse_start + 10:
            pk = ((f - pulse_start - i * 7) % pulse_period) / pulse_period
            px = lerp(ox, xe, pk); py = lerp(y0, ye, pk)
            ctx.set_source_rgba(*WL, 0.85); ctx.arc(px, py, 6 + 6 * pk, 0, 6.3); ctx.fill()
    return ends

def orbit_ribbons(ctx, c, colours, f, k, r=190, squash=0.38, arc_len=1.1, speed=0.09):
    """Flat ink-edged ribbons orbiting a point (gathering power, an aura of colours)."""
    if k <= 0.01: return
    n = len(colours)
    for i, col in enumerate(colours):
        a0 = f * speed + i * 2 * math.pi / n
        ctx.set_line_cap(cairo.LINE_CAP_ROUND)
        for col2, lw in ((INK, 28 * k), (col, 22 * k)):
            ctx.save(); ctx.translate(*c); ctx.scale(1, squash); ctx.new_path(); ctx.arc(0, 0, r * k, a0, a0 + arc_len); ctx.restore()
            ctx.set_source_rgb(*col2); ctx.set_line_width(lw); ctx.stroke()
        ctx.set_line_cap(cairo.LINE_CAP_BUTT)

def braided_beam(ctx, start, end, colours, k, f, width=15, wobble=3):
    """Adjoining flat colour bands from start to end (a cast, a combined power)."""
    if k <= 0: return
    sx, sy = start; ex, ey = end
    ang = math.atan2(ey - sy, ex - sx); nx, ny = -math.sin(ang), math.cos(ang)
    wd = width * k; n = len(colours)
    for i, col in enumerate(colours):
        o = (i - (n - 1) / 2) * wd; wob = math.sin(f * 0.6 + i) * wobble
        def bb(o=o, wob=wob):
            ctx.new_path()
            ctx.move_to(sx + nx * (o - wd / 2) * 0.5, sy + ny * (o - wd / 2) * 0.5)
            ctx.line_to(ex + nx * (o - wd / 2 + wob), ey + ny * (o - wd / 2 + wob))
            ctx.line_to(ex + nx * (o + wd / 2 + wob), ey + ny * (o + wd / 2 + wob))
            ctx.line_to(sx + nx * (o + wd / 2) * 0.5, sy + ny * (o + wd / 2) * 0.5); ctx.close_path()
        shape(ctx, bb, col, lw=2.2)

# ---------------------------------------------------------------- end card: border + plaque
def end_card(ctx, f, title, t0, dur=44, border=64, plaque_w=760, font=UNC, size=50):
    """Final pull back: gold border grows round the whole painting, plaque is lettered, then gilded.
    t0 = first frame of the pull; the card is complete at t0 + dur (44 frames by default).
    Combine with a Cam pull-back (z toward 0.9) over the same frames."""
    sc = dur / 44.0
    T = lambda d: t0 + d * sc
    pull = eio(prog(f, t0, t0 + dur))
    if pull <= 0: return
    bw = border * pull
    def ring():
        ctx.new_path(); ctx.rectangle(0, 0, W, H); ctx.new_sub_path()
        ctx.rectangle(bw, bw, W - 2 * bw, H - 2 * bw)
    rk = prog(f, T(16), T(44))
    def bl(x, y, tilt): return 0.12 + 0.75 * math.exp(-(((x + y * 0.6) - lerp(-200, -200 + 3000 * (W + H * 0.6) / 2568.0, rk)) / 140) ** 2)
    ctx.save(); ctx.set_fill_rule(cairo.FILL_RULE_EVEN_ODD); ring(); ctx.clip(); ctx.set_fill_rule(cairo.FILL_RULE_WINDING)
    gold_leaf(ctx, lambda: (ctx.new_path(), ctx.rectangle(0, 0, W, H)), (0, 0, W, H), bl, seed=99, sq=20)
    ctx.restore()
    ctx.set_source_rgb(*INK); ctx.set_line_width(4); ctx.rectangle(bw, bw, W - 2 * bw, H - 2 * bw); ctx.stroke()
    ctx.set_source_rgb(*VERM); ctx.set_line_width(3); ctx.rectangle(bw - 9, bw - 9, W - 2 * bw + 18, H - 2 * bw + 18); ctx.stroke()
    ctx.set_source_rgb(*INK); ctx.set_line_width(3); ctx.rectangle(2, 2, W - 4, H - 4); ctx.stroke()
    if bw > 20:
        dots(ctx, [(x, bw / 2) for x in range(40, W, 34)] + [(x, H - bw / 2) for x in range(40, W, 34)], r=2, col=WL, a=0.7 * pull)
    pk = ease(prog(f, T(10), T(22)))
    if pk > 0 and title:
        pw, ph, px, py = plaque_w * pk, 96, W / 2, H - border - 8
        def plaque():
            ctx.new_path(); ctx.move_to(px - pw / 2, py - ph / 2); ctx.line_to(px + pw / 2, py - ph / 2)
            ctx.line_to(px + pw / 2 + 24, py); ctx.line_to(px + pw / 2, py + ph / 2); ctx.line_to(px - pw / 2, py + ph / 2)
            ctx.line_to(px - pw / 2 - 24, py); ctx.close_path()
        shape(ctx, plaque, LAPIS, rim=NIGHT2, rimw=8, lw=3.5, hi=WL)
        if pk > 0.95:
            ctx.select_font_face(font); ctx.set_font_size(size); e = ctx.text_extents(title)
            wipe = eio(prog(f, T(22), T(34))); gild = eio(prog(f, T(34), T(42)))
            ctx.save(); ctx.rectangle(px - e.width / 2 - 6, 0, (e.width + 12) * wipe, H); ctx.clip()
            ctx.move_to(px - e.width / 2 - e.x_bearing, py + 17); ctx.text_path(title)
            ctx.set_source_rgb(*mix(VELLUM, GOLD_TOP, gild)); ctx.fill_preserve(); ctx.set_source_rgb(*INK); ctx.set_line_width(1.2); ctx.stroke()
            ctx.restore()
