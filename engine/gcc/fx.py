"""Gilded Cosmos Cutout: magic and impact effects as flat cut shapes (story-agnostic).

Adapted from the house 'magical attack VFX' rule: the same 7-step lifecycle, parameters,
timing and anti-patterns, drawn in this style's language (flat pigment shapes with ink edges,
white-lead pearls, gold rings) instead of additive points.

    spell = Spell('fire', frm=hand, to=(420, 560), t0=500, scale=1.0, intensity=0.8)
    spell.draw(ctx, f)                  # inside the same camera layer as caster and target
    dx, dy = spell.shake(f)             # add to the camera (cx, cy) for the reaction
    spell.cues()                        # {'charge': s, 'cast': s, 'impact': s} for the sound mix
    k = spell.hit_flash(f)              # 0..1 for 2-3 frames: tint the target with it

Lifecycle (frames at 30 fps): 1 charge (motes converge, telegraph ring) -> 2 core (three layers,
pulsing) -> 3 trail (tapered ribbon along a curve, shedding chips) -> 4 burst (<= 2 frame flash,
flattened shockwave, velocity-stretched chips) -> 5 reaction (hit flash, hit-stop, decaying shake)
-> 6 sound cues -> 7 aftermath (status motes for the element, then gone).
Everything is a pure function of f and seeds, so any frame renders the same on its own.

Also here: aura(), embers(), dust_motes(), rune_ring(), shake(), impact_star().
House look: no neon washes, no white-outs, flash alpha <= 0.8 for <= 2 frames, soft radial
light only on the core and the flash. Darken for residue with flat low-alpha shapes, not glow.
"""
import math, random
from dataclasses import dataclass, field
import cairo
from .core import *   # noqa: F401,F403
from .core import INK, WL, GOLD_TOP, clamp, lerp, ease, eio, prog, dark, hexc, shape, poly, dots, ellipse

# element presets: core -> primary -> secondary colours, shape language and motion
PRESETS = {
    'light':     dict(core=hexc('fff4d6'), primary=hexc('e8c060'), secondary=GOLD_TOP, chips='pearl', motion='rise', after='hang'),
    'time':      dict(core=hexc('fff4d6'), primary=hexc('e8c060'), secondary=hexc('ffbf00'), chips='grain', motion='freeze', after='hang'),
    'stone':     dict(core=hexc('f2e2c4'), primary=hexc('b07a48'), secondary=hexc('8b5a2b'), chips='chip', motion='heavy', after='fall'),
    'fire':      dict(core=hexc('f4efe6'), primary=hexc('c8321f'), secondary=hexc('d76343'), chips='ember', motion='rise', after='rise'),
    'ice':       dict(core=hexc('f4efe6'), primary=hexc('4a6fa8'), secondary=hexc('22379a'), chips='shard', motion='brittle', after='fall'),
    'lightning': dict(core=hexc('f8fd55'), primary=hexc('c99a3e'), secondary=hexc('364085'), chips='tick', motion='instant', after='none'),
    'void':      dict(core=hexc('f4efe6'), primary=hexc('ed278f'), secondary=hexc('364085'), chips='petal', motion='suck', after='hang'),
    'water':     dict(core=hexc('e8f1fa'), primary=hexc('4f86cf'), secondary=hexc('22379a'), chips='drop', motion='arc', after='fall'),
    'air':       dict(core=hexc('f4ecd6'), primary=hexc('c9c3dc'), secondary=hexc('9c97b3'), chips='curl', motion='swirl', after='rise'),
    'nature':    dict(core=hexc('f4ecd6'), primary=hexc('3f8f7a'), secondary=hexc('7d9466'), chips='leaf', motion='arc', after='fall'),
}

def _rng(*k): return random.Random(hash(k) & 0xffffffff)

def _chip(ctx, kind, x, y, ang, size, col, a=1.0, stretch=1.0):
    """One flat chip, ink-edged. stretch > 1 elongates it along its motion."""
    ctx.save(); ctx.translate(x, y); ctx.rotate(ang); ctx.scale(stretch, 1)
    s = size
    if kind in ('pearl', 'grain', 'drop'):
        ctx.new_path(); ctx.arc(0, 0, s * (0.55 if kind == 'grain' else 0.8), 0, 6.3)
    elif kind in ('shard', 'tick'):
        ctx.new_path(); poly(ctx, [(-s * 1.4, 0), (0, -s * 0.45), (s * 1.4, 0), (0, s * 0.45)])
    elif kind == 'leaf' or kind == 'petal':
        ctx.new_path(); ctx.move_to(-s, 0); ctx.curve_to(-s * 0.3, -s * 0.9, s * 0.5, -s * 0.7, s, 0)
        ctx.curve_to(s * 0.5, s * 0.7, -s * 0.3, s * 0.9, -s, 0); ctx.close_path()
    elif kind == 'curl':
        ctx.new_path(); ctx.arc(0, 0, s, 0.3, 3.6); ctx.restore()
        ctx.set_source_rgba(*col, a); ctx.set_line_width(max(1.5, size * 0.35)); ctx.stroke(); return
    else:   # chip / ember: irregular quad
        ctx.new_path(); poly(ctx, [(-s, -s * 0.5), (s * 0.7, -s * 0.8), (s, s * 0.4), (-s * 0.6, s * 0.7)])
    ctx.restore()
    ctx.set_source_rgba(*col, a); ctx.fill_preserve()
    ctx.set_source_rgba(*INK, a * 0.9); ctx.set_line_width(1.2); ctx.stroke()

def _bez(p0, p1, p2, t):
    return ((1 - t) ** 2 * p0[0] + 2 * (1 - t) * t * p1[0] + t * t * p2[0],
            (1 - t) ** 2 * p0[1] + 2 * (1 - t) * t * p1[1] + t * t * p2[1])

@dataclass
class Spell:
    element: str
    frm: tuple
    to: tuple
    t0: int                      # frame the charge starts
    scale: float = 1.0           # 1 = a hero's arm reach
    intensity: float = 0.8       # 0..1: counts, shake, flash, sound gain
    charge_s: float = 0.3
    travel_s: float = None       # default from distance
    after_s: float = 2.0
    arc_h: float = 0.18          # trail curve height (fraction of distance)
    seed: int = 0
    primary: tuple = None; secondary: tuple = None; core: tuple = None
    fps: int = 30

    def __post_init__(self):
        p = PRESETS.get(self.element, PRESETS['light'])
        self.P = dict(p); self.P['core'] = self.core or p['core']
        self.P['primary'] = self.primary or p['primary']; self.P['secondary'] = self.secondary or p['secondary']
        d = math.hypot(self.to[0] - self.frm[0], self.to[1] - self.frm[1])
        if self.travel_s is None:
            self.travel_s = 0.06 if p['motion'] == 'instant' else clamp(d / 2600, 0.15, 0.45)
        F = self.fps
        self.f_core = self.t0 + self.charge_s * F
        self.f_cast = self.f_core + 0.12 * F
        self.f_hit = self.f_cast + self.travel_s * F
        self.hitstop = max(1, round(0.04 * F))
        self.f_end = self.f_hit + self.hitstop + self.after_s * F
        mid = ((self.frm[0] + self.to[0]) / 2, (self.frm[1] + self.to[1]) / 2)
        nx, ny = -(self.to[1] - self.frm[1]), (self.to[0] - self.frm[0])
        nl = math.hypot(nx, ny) or 1
        self.ctrl = (mid[0] + nx / nl * d * self.arc_h * (-1 if nx > 0 else 1), mid[1] - abs(ny / nl) * d * self.arc_h)

    # ------------------------------------------------ timing helpers
    def _u(self, f):
        """Attack-local seconds with the hit-stop folded in (time holds for a few frames at impact)."""
        if f > self.f_hit: f = max(self.f_hit, f - self.hitstop)
        return (f - self.t0) / self.fps

    def cues(self):
        """Sound hooks in seconds from the film start (feed audio.Cue)."""
        return dict(charge=self.t0 / self.fps, cast=self.f_cast / self.fps, impact=self.f_hit / self.fps)

    def active(self, f): return self.t0 <= f <= self.f_end

    def hit_flash(self, f):
        return clamp(1 - (f - self.f_hit) / 3) if self.f_hit <= f < self.f_hit + 3 else 0.0

    def shake(self, f, amp=14):
        """Decaying camera shake after impact, proportional to intensity x scale."""
        if f < self.f_hit: return (0.0, 0.0)
        t = (f - self.f_hit) / self.fps; dec = math.exp(-t / 0.08)
        if dec < 0.02: return (0.0, 0.0)
        a = amp * self.intensity * self.scale * dec
        return (a * math.sin(f * 2.7 + 1.1), a * math.cos(f * 3.3))

    # ------------------------------------------------ drawing
    def draw(self, ctx, f):
        if not self.active(f): return
        u = self._u(f); P = self.P; s = self.scale; F = self.fps
        n_mote = int(10 + 22 * self.intensity)
        uc = (self.f_core - self.t0) / F; ucast = (self.f_cast - self.t0) / F; uhit = (self.f_hit - self.t0) / F
        # 1 charge: motes converge, telegraph ring grows
        if u < ucast:
            k = ease(clamp(u / uc))
            for i in range(n_mote):
                r = _rng(self.seed, i, 'm'); a = r.uniform(0, 6.28); d0 = r.uniform(70, 160) * s
                d = d0 * (1 - k) + 6 * s
                x = self.frm[0] + math.cos(a + k * 1.5) * d; y = self.frm[1] + math.sin(a + k * 1.5) * d
                _chip(ctx, P['chips'], x, y, a, (3 + 2 * r.random()) * s, P['primary'] if i % 3 else P['secondary'], 0.4 + 0.6 * k)
            rr = (18 + 40 * k) * s
            ctx.set_source_rgba(*P['secondary'], 0.75 * k); ctx.set_line_width(4 * s); ctx.arc(*self.frm, rr, 0, 6.3); ctx.stroke()
            ctx.set_source_rgba(*INK, 0.6 * k); ctx.set_line_width(1.4); ctx.arc(*self.frm, rr + 4 * s, 0, 6.3); ctx.stroke()
            dots(ctx, [(self.frm[0] + math.cos(q) * rr, self.frm[1] + math.sin(q) * rr) for q in [i * 6.283 / 12 + u * 3 for i in range(12)]], r=1.8 * s, a=0.8 * k)
        # 2 core at the caster until launch
        if uc * 0.6 <= u < uhit:
            pulse = 1 + 0.12 * math.sin(f * 0.9)
            k = ease(clamp((u - uc * 0.6) / (uc * 0.5))) * (1 - ease(clamp((u - ucast) / 0.08)))
            self._core(ctx, self.frm, 16 * s * pulse * (0.4 + 0.6 * k), k)
        # 3 trail from caster to target
        if ucast <= u < uhit + 0.12:
            tk = clamp((u - ucast) / max(1e-3, uhit - ucast)); fade = 1 - clamp((u - uhit) / 0.12)
            n = 26; tail = max(0.0, tk - 0.55)
            pts = [_bez(self.frm, self.ctrl, self.to, lerp(tail, tk, i / (n - 1))) for i in range(n)]
            if P['motion'] == 'instant':   # zigzag bolt
                r = _rng(self.seed, f // 2, 'z'); pts = [(x + r.uniform(-10, 10) * s * (0 < i < n - 1), y + r.uniform(-10, 10) * s * (0 < i < n - 1)) for i, (x, y) in enumerate(pts)]
            top, bot = [], []
            for i in range(n):
                p = pts[i]; q = pts[min(n - 1, i + 1)] if i < n - 1 else pts[i]; pp = pts[max(0, i - 1)]
                ang = math.atan2(q[1] - pp[1], q[0] - pp[0]); w = (2 + 11 * (i / (n - 1)) ** 1.6) * s
                top.append((p[0] - math.sin(ang) * w, p[1] + math.cos(ang) * w)); bot.append((p[0] + math.sin(ang) * w, p[1] - math.cos(ang) * w))
            shape(ctx, lambda: (ctx.new_path(), poly(ctx, top + bot[::-1])), P['primary'], rim=P['secondary'], rimw=3 * s, lw=2.2, hi=WL, alpha=fade)
            for i in range(0, n, 3):   # shed chips drift with part of the head's velocity
                r = _rng(self.seed, i, 'shed'); p = pts[i]
                _chip(ctx, P['chips'], p[0] + r.uniform(-8, 8) * s, p[1] + r.uniform(-8, 8) * s - 10 * (1 - i / n) * s,
                      r.uniform(0, 6.3), 3 * s, P['secondary'], 0.8 * fade)
            if tk < 1: self._core(ctx, pts[-1], 13 * s, fade)
        # 4 burst
        if u >= uhit:
            ub = u - uhit
            if self.f_hit <= f < self.f_hit + 2:   # <= 2 frame flash, capped
                g = cairo.RadialGradient(*self.to, 0, *self.to, 120 * s)
                g.add_color_stop_rgba(0, 1, 0.96, 0.84, 0.8 * self.intensity); g.add_color_stop_rgba(1, 1, 0.9, 0.6, 0)
                ctx.set_source(g); ctx.arc(*self.to, 120 * s, 0, 6.3); ctx.fill()
            if ub < 0.5:   # flattened shockwave ring (ease-out)
                k = 1 - (1 - clamp(ub / 0.45)) ** 3; a = 1 - clamp(ub / 0.5)
                rx, ry = (30 + 170 * k) * s, (12 + 60 * k) * s
                ellipse(ctx, *self.to, rx, ry); ctx.set_source_rgba(*P['secondary'], 0.85 * a); ctx.set_line_width(6 * s * a + 1); ctx.stroke()
                ellipse(ctx, *self.to, rx + 6, ry + 3); ctx.set_source_rgba(*INK, 0.6 * a); ctx.set_line_width(1.5); ctx.stroke()
            if ub < 0.9:   # chip spray with drag (and gravity unless the element rises)
                n_chip = int(10 + 20 * self.intensity); grav = {'rise': -260, 'freeze': 0, 'heavy': 900}.get(P['motion'], 520)
                for i in range(n_chip):
                    r = _rng(self.seed, i, 'c'); a = r.uniform(-math.pi, 0.2) if P['motion'] != 'brittle' else r.uniform(0, 6.28)
                    v = r.uniform(240, 620) * s * (0.6 + 0.6 * self.intensity); drag = 3.2
                    dist = v * (1 - math.exp(-drag * ub)) / drag
                    x = self.to[0] + math.cos(a) * dist; y = self.to[1] + math.sin(a) * dist + 0.5 * grav * ub * ub * s
                    vel = v * math.exp(-drag * ub)
                    _chip(ctx, P['chips'], x, y, a, (3 + 3 * r.random()) * s, P['primary'] if i % 2 else P['secondary'],
                          1 - clamp(ub / 0.9), stretch=1 + clamp(vel / 300, 0, 2.2))
            # 7 aftermath: status motes, then gone
            ua = ub; aft = self.after_s
            if 0.2 < ua < aft:
                k = 1 - clamp((ua - aft * 0.6) / (aft * 0.4))
                for i in range(int(8 + 14 * self.intensity)):
                    r = _rng(self.seed, i, 'a'); x0 = self.to[0] + r.uniform(-70, 70) * s; y0 = self.to[1] + r.uniform(-60, 20) * s
                    mode = P['after']
                    if mode == 'hang': x, y = x0 + math.sin(ua * 1.3 + i) * 3, y0 + math.cos(ua + i) * 2
                    elif mode == 'fall': x, y = x0 + math.sin(ua * 2 + i) * 4, y0 + (ua - 0.2) * r.uniform(40, 90) * s
                    elif mode == 'rise': x, y = x0 + math.sin(ua * 2.4 + i) * 6, y0 - (ua - 0.2) * r.uniform(40, 110) * s
                    else: continue
                    _chip(ctx, P['chips'], x, y, r.uniform(0, 6.3) + ua, 2.6 * s, P['secondary'] if i % 2 else P['core'], 0.8 * k)

    def _core(self, ctx, c, r, k):
        """Three layers: inner core pearl, mid primary star cut shape, sparse outer secondary pearls."""
        if k <= 0: return
        P = self.P
        g = cairo.RadialGradient(*c, 0, *c, r * 2.2); g.add_color_stop_rgba(0, *P['core'], 0.55 * k); g.add_color_stop_rgba(1, *P['core'], 0)
        ctx.set_source(g); ctx.arc(*c, r * 2.2, 0, 6.3); ctx.fill()
        star = []
        for i in range(12):
            a = i * math.pi / 6; rr = r * (1.25 if i % 2 == 0 else 0.6)
            star.append((c[0] + math.cos(a) * rr, c[1] + math.sin(a) * rr))
        shape(ctx, lambda: (ctx.new_path(), poly(ctx, star)), P['primary'], lw=2, alpha=k)
        ctx.new_path(); ctx.arc(*c, r * 0.5, 0, 6.3); ctx.set_source_rgba(*P['core'], k); ctx.fill_preserve()
        ctx.set_source_rgba(*INK, k); ctx.set_line_width(1.4); ctx.stroke()
        dots(ctx, [(c[0] + math.cos(a) * r * 1.8, c[1] + math.sin(a) * r * 1.8) for a in [i * 1.047 + k for i in range(6)]], r=2.2, col=P['secondary'], a=0.9 * k)

# ---------------------------------------------------------------- other effects
def shake(f, t0, amp=12, decay_s=0.25, fps=30):
    """Camera shake starting at frame t0, decaying over ~decay_s. Returns (dx, dy)."""
    if f < t0: return (0.0, 0.0)
    d = math.exp(-((f - t0) / fps) / (decay_s / 3))
    return (amp * d * math.sin(f * 2.7 + 0.4), amp * d * math.cos(f * 3.1))

def aura(ctx, c, r, col, f, k=1.0, petals=9, squash=1.0, seed=0):
    """Flat flame-petal aura around a figure or object: cut shapes, ink edged, flickering."""
    if k <= 0: return
    for layer, (rr, cc, al) in enumerate(((r * 1.15, dark(col, 0.85), 0.55), (r, col, 0.75))):
        pts = []
        for i in range(petals * 2):
            a = i * math.pi / petals + layer * 0.2
            fl = 1 + 0.12 * math.sin(f * 0.35 + i * 1.7 + seed)
            rad = rr * k * (1.18 * fl if i % 2 == 0 else 0.82)
            pts.append((c[0] + math.cos(a) * rad, c[1] + math.sin(a) * rad * squash))
        shape(ctx, lambda pts=pts: (ctx.new_path(), smooth_path(ctx, pts)), cc, lw=2.2, alpha=al * k)

def embers(ctx, box, f, n=24, col=hexc('d76343'), seed=0, rise=60, fps=30):
    """Rising embers inside box (x0, y0, x1, y1): seeded, loop smoothly."""
    x0, y0, x1, y1 = box; t = f / fps
    for i in range(n):
        r = _rng(seed, i, 'e'); sp = r.uniform(0.6, 1.4) * rise; ph = r.uniform(0, 1)
        life = ((t * sp / (y1 - y0)) + ph) % 1
        x = r.uniform(x0, x1) + math.sin(t * 2 + i) * 8; y = y1 - life * (y1 - y0)
        _chip(ctx, 'ember', x, y, t * 3 + i, r.uniform(2, 4), col if i % 3 else GOLD_TOP, math.sin(math.pi * life))

def dust_motes(ctx, box, f, n=40, col=WL, seed=0, fps=30, a=0.35):
    """Slow white-lead motes drifting in a light shaft or a still room."""
    x0, y0, x1, y1 = box; t = f / fps
    for i in range(n):
        r = _rng(seed, i, 'd')
        x = x0 + ((r.uniform(0, 1) + t * r.uniform(0.004, 0.012)) % 1) * (x1 - x0)
        y = y0 + ((r.uniform(0, 1) + math.sin(t * 0.4 + i) * 0.01) % 1) * (y1 - y0)
        ctx.set_source_rgba(*col, a * (0.5 + 0.5 * math.sin(t + i))); ctx.arc(x, y, r.uniform(1, 2.2), 0, 6.3); ctx.fill()

def rune_ring(ctx, c, r, k, f, col=GOLD_TOP, n=12, squash=1.0, spin=0.02):
    """A circle of simple carved marks that draws itself on (k 0..1) and turns slowly.
    Marks are abstract strokes, not letters from any real script."""
    if k <= 0: return
    ctx.save(); ctx.translate(*c); ctx.scale(1, squash)
    ctx.set_source_rgba(*col, 0.9); ctx.set_line_width(5); ctx.arc(0, 0, r, -1.57, -1.57 + 6.283 * k); ctx.stroke()
    ctx.set_source_rgba(*INK, 0.8); ctx.set_line_width(1.5); ctx.arc(0, 0, r + 6, -1.57, -1.57 + 6.283 * k); ctx.stroke()
    for i in range(n):
        if i / n > k: break
        a = i * 6.283 / n + f * spin; x, y = math.cos(a) * (r - 18), math.sin(a) * (r - 18)
        ctx.save(); ctx.translate(x, y); ctx.rotate(a + 1.57)
        ctx.set_source_rgba(*col, 0.95); ctx.set_line_width(3)
        v = i % 4
        if v == 0: ctx.move_to(-6, -7); ctx.line_to(0, 7); ctx.line_to(6, -7)
        elif v == 1: ctx.move_to(-6, 0); ctx.line_to(6, 0); ctx.move_to(0, -7); ctx.line_to(0, 7)
        elif v == 2: ctx.arc(0, 0, 6, 0.5, 5.8)
        else: ctx.move_to(-5, -7); ctx.line_to(5, 0); ctx.line_to(-5, 7)
        ctx.stroke(); ctx.restore()
    ctx.restore()

def impact_star(ctx, c, r, col=GOLD_TOP, k=1.0, points=8):
    """Flat comic-book impact star with ink edge (for non-magic hits: a fall, a blow, a door slam)."""
    if k <= 0: return
    pts = []
    for i in range(points * 2):
        a = i * math.pi / points; rr = r * k * (1 if i % 2 == 0 else 0.45)
        pts.append((c[0] + math.cos(a) * rr, c[1] + math.sin(a) * rr))
    shape(ctx, lambda: (ctx.new_path(), poly(ctx, pts)), col, rim=dark(col, 0.8), rimw=4, lw=2.6, hi=WL, alpha=clamp(k * 1.5))
