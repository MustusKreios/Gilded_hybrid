"""Painted skies for Gilded Hybrid sets: one smooth, dithered gradient (no visible colour steps) and what the
time of day puts in it.

    night   moon with a soft halo, stars of three sizes plus a few four-point glints, a thin cloud or two
    dawn    a low warm sun with a glow on the horizon, pink-edged clouds   (also 'morning')
    day     a high sun with a soft glow, white clouds
    sunset  a big low sun, warm clouds

The night gradient goes deep indigo at the top to violet at the horizon, like the study's night scenes
(comparison scene 13): many stops, blended in float and dithered before it becomes 8-bit, so it can't band.

    from hybrid.sky import sky_backdrop
    def paint(ctx, w, h):
        sky_backdrop(ctx, w, h, 'night', horizon=0.74, seed=21)
        ... mountains, hills, castles on top ...

Clouds keep the pigment recipe (fill, darker rim, ink line). The sun and moon glow and melt into the wash like
the study's (comparison scene 13): they are mixed into the gradient in float with a wide bloom and a bright halo,
and their discs have soft edges, no ink line. moon() and sun() still draw the older inked discs for a prop or sign.
"""
import math
import numpy as np
import cairo
from gcc.core import shape, dark, INK, WL, hexc

# top -> horizon stops (position 0..1 of the way down to the horizon, colour)
GRADIENTS = dict(
    day=[(0.0, '3a68bb'), (0.35, '5a8ad6'), (0.7, '8fb3e2'), (1.0, 'dbe8f2')],
    dawn=[(0.0, '4f5d9e'), (0.35, '8a7bb0'), (0.65, 'e0a3a0'), (0.85, 'f4c49a'), (1.0, 'f9e2b4')],
    sunset=[(0.0, '4a3f84'), (0.3, '8a5a92'), (0.6, 'd47e6e'), (0.85, 'f2a66a'), (1.0, 'f7d39a')],
    night=[(0.0, '141541'), (0.3, '25226a'), (0.6, '3f3488'), (0.85, '6a54a6'), (1.0, '8a70b8')],
)
GRADIENTS['morning'] = GRADIENTS['dawn']

def _rgb(c): return np.array(hexc(c), np.float32) if isinstance(c, str) else np.array(c, np.float32)

def gradient_surface(w, h, stops, horizon=0.74, seed=0, below=None, lights=()):
    """A vertical gradient as a cairo surface, mixed in float and dithered (+-0.5 of an 8-bit step, triangular),
    so even a dark night wash shows no bands. stops: [(pos 0..1 down to the horizon, colour)]."""
    ys = np.arange(h, dtype=np.float32) / max(1, h * horizon - 1)
    ys = np.clip(ys, 0, 1)
    pos = np.array([p for p, _ in stops], np.float32)
    cols = np.stack([_rgb(c) for _, c in stops])
    # smooth (smoothstep) interpolation between stops so the joins have no kinks
    idx = np.clip(np.searchsorted(pos, ys, side='right') - 1, 0, len(pos) - 2)
    t = (ys - pos[idx]) / np.maximum(1e-6, pos[idx + 1] - pos[idx]); t = np.clip(t, 0, 1); t = t * t * (3 - 2 * t)
    row = cols[idx] * (1 - t)[:, None] + cols[idx + 1] * t[:, None]          # h x 3, 0..1
    if below is not None:
        row[int(h * horizon):] = _rgb(below)
    img = np.repeat(row[:, None, :], w, axis=1) * 255.0
    for L in lights:                       # moon and sun are mixed in float too, so their glow blends without rings
        _light(img, *L)
    rng = np.random.default_rng(seed)
    img += rng.random((h, w, 1), dtype=np.float32) - rng.random((h, w, 1), dtype=np.float32)   # triangular dither
    img = np.clip(np.round(img), 0, 255).astype(np.uint8)
    a = np.empty((h, w, 4), np.uint8)
    a[..., 0] = img[..., 2]; a[..., 1] = img[..., 1]; a[..., 2] = img[..., 0]; a[..., 3] = 255    # cairo is BGRA
    surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, w, h)
    st = surf.get_stride(); buf = np.ndarray((h, st // 4, 4), np.uint8, surf.get_data())
    buf[:, :w] = a; surf.mark_dirty()
    return surf

def glow(ctx, x, y, r, col, k=0.5):
    """A soft radial glow (halo of the moon, warmth around the sun)."""
    g = cairo.RadialGradient(x, y, 0, x, y, r)
    c = _rgb(col)
    for p, a in ((0.0, k), (0.25, k * 0.55), (0.55, k * 0.18), (1.0, 0.0)):
        g.add_color_stop_rgba(p, float(c[0]), float(c[1]), float(c[2]), a)
    ctx.set_source(g); ctx.arc(x, y, r, 0, 2 * math.pi); ctx.fill()

def moon(ctx, x, y, r, phase=0.0, sky='3f3488'):
    """A full moon (phase 0) or a crescent (phase 0.3-0.7), with craters, in the pigment recipe."""
    glow(ctx, x, y, r * 3.2, 'f4ecd6', 0.32)
    face = hexc('f4ecd6')
    shape(ctx, lambda: (ctx.new_path(), ctx.arc(x, y, r, 0, 2 * math.pi)), face, rim=hexc('d9cfb4'), rimw=max(3, r * 0.09), lw=max(2.5, r * 0.055))
    for dx, dy, cr in ((-0.32, -0.2, 0.18), (0.25, 0.28, 0.13), (0.3, -0.35, 0.09), (-0.1, 0.42, 0.08)):
        ctx.set_source_rgba(*dark(face, 0.86), 0.9); ctx.arc(x + dx * r, y + dy * r, cr * r, 0, 2 * math.pi); ctx.fill()
    if phase > 0.05:                     # a crescent: the sky's colour bites the disc
        ox = r * (0.2 + 1.2 * phase)
        ctx.save(); ctx.arc(x, y, r + 0.5, 0, 2 * math.pi); ctx.clip()
        ctx.set_source_rgb(*hexc(sky)); ctx.arc(x + ox, y - r * 0.15, r * 0.98, 0, 2 * math.pi); ctx.fill()
        ctx.restore()
        ctx.set_source_rgb(*INK); ctx.set_line_width(max(2.5, r * 0.055)); ctx.arc(x, y, r, 0, 2 * math.pi); ctx.stroke()
    ctx.set_source_rgba(*WL, 0.85); ctx.set_line_width(max(2, r * 0.05))
    ctx.arc(x, y, r * 0.78, math.radians(200), math.radians(250)); ctx.stroke()

def sun(ctx, x, y, r, warm=False):
    """A painted sun disc with a glow; warm=True for dawn and sunset."""
    col = hexc('f7c25a') if not warm else hexc('f59a4a')
    glow(ctx, x, y, r * (4.0 if warm else 3.2), 'fff1c4' if not warm else 'ffc58a', 0.55 if warm else 0.45)
    shape(ctx, lambda: (ctx.new_path(), ctx.arc(x, y, r, 0, 2 * math.pi)), col, rim=dark(col, 0.86), rimw=max(3, r * 0.1), lw=max(2.5, r * 0.05), hi=WL)

def star(ctx, x, y, r, a=0.9, glint=False):
    if not glint:
        ctx.set_source_rgba(*WL, a); ctx.arc(x, y, r, 0, 2 * math.pi); ctx.fill(); return
    ctx.set_source_rgba(*WL, a)
    ctx.move_to(x, y - r * 3); ctx.curve_to(x + r * 0.4, y - r * 0.4, x + r * 0.4, y - r * 0.4, x + r * 3, y)
    ctx.curve_to(x + r * 0.4, y + r * 0.4, x + r * 0.4, y + r * 0.4, x, y + r * 3)
    ctx.curve_to(x - r * 0.4, y + r * 0.4, x - r * 0.4, y + r * 0.4, x - r * 3, y)
    ctx.curve_to(x - r * 0.4, y - r * 0.4, x - r * 0.4, y - r * 0.4, x, y - r * 3); ctx.close_path(); ctx.fill()
    glow(ctx, x, y, r * 5, 'f4ecd6', 0.25)

def cloud(ctx, cx, cy, s, fill=WL, lw=7, shade=None):
    def mk():
        ctx.new_path()
        for dx, dy, r in ((-90, 10, 60), (-20, -25, 80), (60, 0, 70), (120, 20, 50), (30, 30, 55)):
            ctx.arc(cx + dx * s, cy + dy * s, r * s, 0, 2 * math.pi); ctx.close_path()
    ctx.save(); mk(); ctx.set_source_rgb(*INK); ctx.set_line_width(lw); ctx.stroke_preserve(); ctx.fill(); ctx.restore()
    ctx.save(); mk(); ctx.set_source_rgb(*fill); ctx.fill(); ctx.restore()
    sh = shade or dark(fill, 0.9)          # a flat underside, so it reads as painted, not airbrushed
    ctx.save(); mk(); ctx.clip(); ctx.set_source_rgb(*sh); ctx.rectangle(cx - 200 * s, cy + 22 * s, 400 * s, 120 * s); ctx.fill(); ctx.restore()

def _smooth(e0, e1, x):
    t = np.clip((x - e0) / (e1 - e0), 0, 1); return t * t * (3 - 2 * t)

def _light(img, kind, x, y, r, warm=False):
    """A glowing, soft-edged sun or moon blended into the sky wash (float, before the dither), like the study's
    scene-13 moon. Four layers, each a smooth curve with no edge, worked over the whole sky so nothing is cut off:
    a wide circular tint of the sky around the body, a soft bloom, a bright inner halo, and a disc whose edge
    melts into the halo. No ink line."""
    h, w, _ = img.shape
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    d = np.hypot(xx - x, yy - y) / r
    sub = img / 255.0
    tail = lambda s, p=1.5: 1.0 / (1.0 + (d / s) ** 2) ** p          # smooth long fall-off, never a step
    def screen(col, a):
        nonlocal sub
        c = _rgb(col)[None, None, :]
        sub = 1.0 - (1.0 - sub) * (1.0 - c * a[..., None])
    def tint(col, a):                                                  # pull the sky colour toward the light
        nonlocal sub
        sub = sub * (1 - a[..., None]) + _rgb(col)[None, None, :] * a[..., None]
    if kind == 'moon':
        # the study's measured moon glow: core #e6eef7, glow #bdd4f7
        tint('9aa2dc', 0.55 * tail(8.0, 1.1))                           # circular gradient: the sky lifts toward the moon
        screen('bdd4f7', 0.70 * tail(3.2))                              # wide cool bloom
        screen('e6eef7', 0.55 * np.exp(-(d / 1.8) ** 2))               # bright halo
        core, edge = _rgb('fffffb'), _rgb('eef1f6')
        disc = core[None, None] * (1 - 0.3 * np.clip(d, 0, 1)[..., None] ** 2) + edge[None, None] * 0.3 * np.clip(d, 0, 1)[..., None] ** 2
        for cx, cy, cr, k in ((-0.32, -0.2, 0.22, 0.09), (0.25, 0.28, 0.16, 0.08), (0.3, -0.35, 0.11, 0.07), (-0.1, 0.42, 0.10, 0.06), (0.05, -0.02, 0.3, 0.045)):
            m = np.exp(-((np.hypot(xx - (x + cx * r), yy - (y + cy * r)) / (cr * r)) ** 2) * 1.6)
            disc = disc * (1 - k * m[..., None])
        a = 1.0 - _smooth(0.78, 1.16, d)
    else:
        if warm:
            tint('ffc488', 0.62 * tail(8.0, 1.1))                       # circular gradient: warm sky around a low sun
            screen('ffb070', 0.80 * tail(3.2))
            screen('ffe2b8', 0.6 * np.exp(-(d / 1.9) ** 2))
            core, edge = _rgb('fffefa'), _rgb('fff3dc')
        else:
            tint('e9f2fc', 0.55 * tail(8.0, 1.1)); tint('fff4d6', 0.35 * tail(3.5, 1.3))                       # circular gradient: pale gold sky around the sun
            screen('fff0c0', 0.80 * tail(3.0))
            screen('fffbe6', 0.55 * np.exp(-(d / 1.8) ** 2))
            core, edge = _rgb('ffffff'), _rgb('fffbea')
        t = np.clip(d, 0, 1)[..., None] ** 3
        disc = core[None, None] * (1 - t) + edge[None, None] * t
        a = 1.0 - _smooth(0.8, 1.15, d)
    sub = sub * (1 - a[..., None]) + disc * a[..., None]
    img[:] = np.clip(sub, 0, 1) * 255.0

def sky_backdrop(ctx, w, h, kind, horizon=0.74, seed=21, clouds=None, body=True, below=None, low=0.66):
    """Paint a whole sky: the gradient, then the sun or moon and stars, then clouds. Draw land on top.
    kind: 'night' | 'dawn' (= 'morning') | 'day' | 'sunset'. clouds: how many (default per kind).
    low: how far down toward the horizon the sun or moon sits (0 top .. 1 horizon). A set's camera usually sees
    only the band of sky just above the land, so keep it there (0.5-0.7) or the moon is never in frame."""
    kind = 'dawn' if kind == 'morning' else kind
    stops = GRADIENTS[kind]
    hy = h * horizon
    lights = []
    if body:
        if kind == 'night': lights = [('moon', w * 0.3, hy * low, min(w, h) * 0.06)]
        elif kind == 'day': lights = [('sun', w * 0.62, hy * (low - 0.05), min(w, h) * 0.065)]
        elif kind == 'dawn': lights = [('sun', w * 0.3, hy * 0.82, min(w, h) * 0.08, True)]
        else: lights = [('sun', w * 0.7, hy * 0.86, min(w, h) * 0.1, True)]
    ctx.set_source_surface(gradient_surface(w, h, stops, horizon, seed, below=below, lights=lights), 0, 0); ctx.paint()
    rng = np.random.default_rng(seed)
    def clear_of_body(cx, cy, s):            # clouds may brush the sun or moon but never bury it
        for L in lights:
            if abs(cx - L[1]) < (150 * s + L[3] * 0.6) and abs(cy - L[2]) < (60 * s + L[3] * 0.6): return False
        return True
    if kind == 'night':
        for _ in range(int(w * h / 9000)):
            y = rng.uniform(0, hy * 0.92)
            a = rng.uniform(0.5, 1.0) * (1 - 0.5 * y / hy)                  # fainter near the horizon haze
            sx = rng.uniform(0, w)
            for L in lights:                                               # the moon's glow washes out nearby stars
                a *= float(np.clip(np.hypot(sx - L[1], y - L[2]) / (L[3] * 5.0), 0.0, 1.0)) ** 1.5
            star(ctx, sx, y, rng.choice([1.2, 1.8, 2.6], p=[0.6, 0.3, 0.1]), a)
        for _ in range(5):
            gx, gy, gs = rng.uniform(0.05, 0.95) * w, rng.uniform(0.05, 0.45) * hy, rng.uniform(2.6, 3.6)
            if all(np.hypot(gx - L[1], gy - L[2]) > L[3] * 4 for L in lights):
                star(ctx, gx, gy, gs, 0.95, glint=True)
        glow(ctx, w * 0.5, hy, w * 0.9, stops[-1][1], 0.35)                    # horizon glow
        ncl = 2 if clouds is None else clouds
        for _ in range(ncl):
            for _try in range(12):
                cx, cy, cs = rng.uniform(0.15, 0.85) * w, rng.uniform(0.5, 0.8) * hy, rng.uniform(0.6, 0.9)
                if clear_of_body(cx, cy, cs): break
            cloud(ctx, cx, cy, cs, fill=hexc('6d5fae'), lw=5, shade=hexc('5d4f9c'))
    else:
        cl = dict(day=(WL, None), dawn=(hexc('f9dcc8'), hexc('eab0a4')), sunset=(hexc('f7d0b8'), hexc('e09a8a')))[kind]
        ncl = (6 if kind == 'day' else 5) if clouds is None else clouds
        for _ in range(ncl):
            for _try in range(12):
                cx, cy, cs = rng.uniform(0.05, 0.95) * w, rng.uniform(0.3, 0.78) * hy, rng.uniform(0.8, 1.4)
                if clear_of_body(cx, cy, cs): break
            cloud(ctx, cx, cy, cs, fill=cl[0], shade=cl[1])
