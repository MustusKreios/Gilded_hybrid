"""Distinct faces for Gilded cutout characters (front view).

Every cast member used to share one face: a perfect circle, the same eyes and nose, and one U-shaped beard
that only changed colour and stuck out past the jaw. A Face gives each character their own head shape,
eyes, brows, nose, ears, hair, beard, moustache, age lines and marks, all drawn with the house pigment
recipe (flat fill, darker rim inside the outline, ink line, white-lead highlight), so the Gilded look stays.
Beards and hair are built from the head's own outline, so they always sit on the face they belong to.

    from hybrid.faces import Face
    KING = Look(..., beard=True, face=Face(shape='long', eyes='lidded', brows='thick', nose='long',
                                           beard='forked', mustache='handlebar', lines=1))

Look.beard still switches the beard on and off (a beard can grow during a story); Face.beard picks its cut.
With no Face on the Look, figure_front draws the classic round head exactly as before.

Shapes:    round (the classic head), oval, long, square, pear (jowly), heart (narrow chin), bean, wide
Eyes:      dot (classic), lidded (heavy upper lid, deadpan), narrow (squint), round (always wide), beady, tired
Brows:     thin (classic), thick, bushy, arched, angry (low and slanted), unibrow
Noses:     tick (classic), button, bulb, long (hooked), broad, pointy
Hair:      short, long, hood, none, bald, balding, curly, spiky, bowl, topknot, receding, swept (None: Look.hair_style)
Beards:    full, short, long, forked, pointed, goatee, chinstrap, mutton, stubble, braid
Moustache: none, thin, walrus, handlebar, chevron, pencil, droopy
Marks:     scar, mole, freckles, patch (eye patch)          Glasses: round, square
"""
import math
from dataclasses import dataclass
import cairo
from gcc.core import INK, WL, shape, ellipse, dark, clamp, mix, smooth_path

@dataclass
class Face:
    shape: str = 'round'
    width: float = 1.0          # head width factor
    height: float = 1.0         # head height factor
    tilt: float = 0.0           # head outline tilt in degrees (a hand-drawn lean of the skull, not acting)
    asym: float = 0.0           # one side of the jaw fuller (+ near side)
    eyes: str = 'dot'
    eye_gap: float = 15.0       # half the distance between the eyes (classic 15)
    eye_y: float = -2.0
    eye_size: float = 1.0
    brows: str = 'thin'
    brow_col: tuple = None      # default: the hair colour for thick brows, ink for thin ones
    nose: str = 'tick'
    mouth_y: float = 22.0
    mouth_w: float = 1.0
    ears: bool = False
    hair: str = None            # None: use Look.hair_style
    beard: str = 'full'         # the cut used when Look.beard is on
    beard_col: tuple = None     # default: Look.hair
    mustache: str = 'none'
    lines: int = 0              # 0 smooth, 1 a few age lines, 2 old
    mark: str = None
    glasses: str = None
    glasses_col: tuple = None
    shift: float = 0.0          # features slide this many px toward the facing side (a hint of a 3/4 turn)

    def but(self, **kw):
        from dataclasses import replace
        return replace(self, **kw)

# a, b (half width / height), n_top (crown: <2 pointier), n_bot (jaw: >2 fuller/squarer), egg (+ wider at the chin),
# jaw (extra width low on the face)
SHAPES = dict(
    round=(40, 40, 2.0, 2.0, 0.00, 0.00),
    oval=(37, 44, 1.9, 2.1, -0.06, 0.00),
    long=(34, 49, 1.9, 2.3, -0.05, 0.00),
    square=(41, 41, 2.5, 3.6, 0.00, 0.06),
    pear=(38, 42, 1.8, 2.8, 0.16, 0.10),
    heart=(41, 43, 2.3, 1.7, -0.20, 0.00),
    bean=(42, 40, 1.75, 2.3, -0.12, 0.00),
    wide=(46, 38, 2.2, 2.6, 0.03, 0.05),
)
N_PTS = 120

def _sg(v): return 1.0 if v >= 0 else -1.0

def head_geom(F, sd=1):
    a, b, nt, nb, egg, jaw = SHAPES.get(F.shape, SHAPES['round'])
    return dict(a=a * F.width, b=b * F.height, nt=nt, nb=nb, egg=egg, jaw=jaw, asym=F.asym * sd)

def contour(F, sd=1, n=N_PTS, grow=0.0):
    """Head outline points, clockwise on screen from 3 o'clock, centred on (0, 0). grow pushes it out (px)."""
    g = head_geom(F, sd); pts = []
    rot = math.radians(F.tilt)
    for i in range(n):
        th = 2 * math.pi * i / n
        c, s = math.cos(th), math.sin(th)
        nn = g['nt'] if s < 0 else g['nb']
        X = _sg(c) * abs(c) ** (2 / nn); Y = _sg(s) * abs(s) ** (2 / nn)
        X *= (1 + g['egg'] * Y) * (1 + g['asym'] * _sg(X) * max(0.0, Y))
        if Y > 0: X *= 1 + g['jaw'] * Y * Y
        x, y = g['a'] * X, g['b'] * Y
        if grow:
            r = math.hypot(x, y) or 1.0; x += grow * x / r; y += grow * y / r
        pts.append((x * math.cos(rot) - y * math.sin(rot), x * math.sin(rot) + y * math.cos(rot)))
    return pts

def _poly(ctx, pts, closed=True):
    ctx.new_path(); ctx.move_to(*pts[0])
    for p in pts[1:]: ctx.line_to(*p)
    if closed: ctx.close_path()

def _side_x(pts, y, side):
    """x of the outline at height y on one side (+1 right, -1 left)."""
    best = None
    for (x0, y0), (x1, y1) in zip(pts, pts[1:] + pts[:1]):
        if (y0 - y) * (y1 - y) <= 0 and y0 != y1:
            x = x0 + (x1 - x0) * (y - y0) / (y1 - y0)
            if x * side > 0 and (best is None or abs(x) > abs(best)): best = x
    return best if best is not None else side * 30.0

def _arc_pts(pts, y_from, lower=True):
    """Outline points below (lower=True) or above y_from, in order from the right side round to the left."""
    n = len(pts)
    def wrap(k): return k + 2 * math.pi if k < -math.pi / 2 else k
    if lower:      # right side .. chin .. left side
        idx = [i for i in range(n) if pts[i][1] >= y_from]
        idx.sort(key=lambda i: wrap(math.atan2(pts[i][1], pts[i][0])))
    else:          # right side .. crown .. left side
        idx = [i for i in range(n) if pts[i][1] <= y_from]
        idx.sort(key=lambda i: wrap(math.atan2(-pts[i][1], pts[i][0])))
    return [pts[i] for i in idx]

# ---------------------------------------------------------------- hair
def back_hair(ctx, cx, cy, F, L, sd):
    """Long hair falling behind the shoulders (drawn before the body)."""
    g = head_geom(F, sd); a, b = g['a'], g['b']
    def mk():
        ctx.new_path(); ctx.move_to(cx - a - 4, cy - 10)
        ctx.curve_to(cx - a - 12, cy + 40, cx - a - 10, cy + 80, cx - a + 2, cy + b + 56)
        ctx.line_to(cx + a - 2, cy + b + 56); ctx.curve_to(cx + a + 10, cy + 80, cx + a + 12, cy + 40, cx + a + 4, cy - 10)
        ctx.curve_to(cx + a, cy - b - 20, cx - a, cy - b - 20, cx - a - 4, cy - 10); ctx.close_path()
    shape(ctx, mk, L.hair, rim=dark(L.hair, 0.7), rimw=4, lw=2.6)

def _hair_cap(F, sd, side_y, grow, lift, fringe, bumps=0, spikes=0):
    pts = contour(F, sd, grow=grow)
    top = _arc_pts(pts, side_y, lower=False)
    g = head_geom(F, sd); b = g['b']
    out = []
    for i, (x, y) in enumerate(top):
        up = clamp(-y / b)
        yy = y - lift * up ** 2
        if bumps:
            yy -= 3.5 * abs(math.sin(i * math.pi * bumps / len(top))) * (0.4 + up)
            x += 2.0 * math.sin(i * math.pi * bumps / len(top)) * _sg(x)
        if spikes and i % 6 == 3 and up > 0.25:
            r = math.hypot(x, yy) or 1; x += 9 * x / r; yy += 9 * yy / r
        out.append((x, yy))
    return out + fringe

def draw_hair(ctx, F, L, sd, style):
    g = head_geom(F, sd); a, b = g['a'], g['b']
    hair, rimc = L.hair, dark(L.hair, 0.7)
    def cap(pts):
        shape(ctx, lambda: (ctx.new_path(), smooth_path(ctx, pts, closed=True), ctx.close_path()), hair, rim=rimc, rimw=4, lw=2.8)
    if style in ('short', 'long'):
        fr = [(-sd * a * 0.98, 6), (-sd * a * 0.78, -0.12 * b), (-sd * a * 0.5, -0.38 * b), (-sd * a * 0.15, -0.46 * b),
              (sd * a * 0.2, -0.36 * b), (sd * a * 0.55, -0.32 * b), (sd * a * 0.85, -0.1 * b), (sd * a * 0.99, 6)]
        if sd > 0: fr = fr  # fringe sweeps toward the near side
        fr.sort(key=lambda p: p[0]); fr = fr[::-1] if False else fr
        cap(_hair_cap(F, sd, 6, 3, 10, sorted(fr, key=lambda p: p[0])))
        ctx.set_source_rgba(*L.hair_shine, 0.8); ctx.set_line_width(2)
        ctx.move_to(-sd * a * 0.5, -b * 0.8); ctx.curve_to(-sd * a * 0.15, -b - 4, sd * a * 0.2, -b - 4, sd * a * 0.5, -b * 0.82); ctx.stroke()
    elif style == 'swept':
        fr = [(-a * 0.99, 4), (-a * 0.7, -0.5 * b), (sd * a * 0.1, -0.62 * b), (sd * a * 0.7, -0.3 * b), (a * 0.99, 4)]
        fr = sorted(fr, key=lambda p: p[0])
        pts = _hair_cap(F, sd, 4, 4, 16, fr)
        cap(pts)
        ctx.set_source_rgba(*L.hair_shine, 0.8); ctx.set_line_width(2)
        ctx.move_to(-sd * a * 0.6, -b * 0.85); ctx.curve_to(-sd * a * 0.1, -b - 12, sd * a * 0.4, -b - 6, sd * a * 0.75, -b * 0.55); ctx.stroke()
    elif style == 'bowl':
        fr = [(-a * 1.0, 0.12 * b), (-a * 0.9, -0.22 * b), (0, -0.28 * b), (a * 0.9, -0.22 * b), (a * 1.0, 0.12 * b)]
        cap(_hair_cap(F, sd, 0.12 * b, 4, 4, fr))
        ctx.set_source_rgba(*L.hair_shine, 0.8); ctx.set_line_width(2)
        ctx.move_to(-a * 0.55, -b * 0.75); ctx.curve_to(-a * 0.2, -b - 6, a * 0.2, -b - 6, a * 0.55, -b * 0.75); ctx.stroke()
    elif style == 'curly':
        fr = [(-a * 1.0, 4), (-a * 0.7, -0.35 * b), (-a * 0.3, -0.42 * b), (a * 0.1, -0.5 * b), (a * 0.5, -0.4 * b), (a * 1.0, 4)]
        cap(_hair_cap(F, sd, 4, 6, 8, fr, bumps=9))
        dark_c = dark(L.hair, 0.6); ctx.set_source_rgb(*dark_c); ctx.set_line_width(1.6)
        for k in range(7):
            x = -a * 0.7 + k * a * 0.23; y = -b * 0.75 - 4 * math.sin(k)
            ctx.new_path(); ctx.arc(x, y, 4, 0.5, 3.6); ctx.stroke()
    elif style == 'spiky':
        fr = [(-a * 0.98, 4), (-a * 0.6, -0.42 * b), (-a * 0.15, -0.5 * b), (a * 0.3, -0.44 * b), (a * 0.7, -0.36 * b), (a * 0.98, 4)]
        pts = contour(F, sd, grow=3); top = _arc_pts(pts, 4, lower=False)
        out = []
        for i, (x, y) in enumerate(top):
            up = clamp(-y / b); r = math.hypot(x, y) or 1
            k = (10 + 4 * up) if (i % 8 == 4 and up > 0.2) else 0
            out.append((x + k * x / r, y - 6 * up ** 2 + k * y / r))
        shape(ctx, lambda: (_poly(ctx, out + fr)), hair, rim=rimc, rimw=4, lw=2.8)
    elif style == 'topknot':
        shape(ctx, lambda: (ctx.new_path(), ctx.arc(0, -b - 12, 13, 0, 6.3)), hair, rim=rimc, rimw=4, lw=2.6)
        shape(ctx, lambda: (ctx.new_path(), ctx.rectangle(-7, -b - 2, 14, 6)), dark(L.hair, 0.6), lw=2)
        fr = [(-a * 0.99, 2), (-a * 0.75, -0.5 * b), (0, -0.62 * b), (a * 0.75, -0.5 * b), (a * 0.99, 2)]
        cap(_hair_cap(F, sd, 2, 2, 2, fr))
    elif style == 'receding':
        fr = [(-a * 0.99, 4), (-a * 0.8, -0.5 * b), (-a * 0.45, -0.66 * b), (-a * 0.25, -0.7 * b), (0, -0.62 * b),
              (a * 0.25, -0.7 * b), (a * 0.45, -0.66 * b), (a * 0.8, -0.5 * b), (a * 0.99, 4)]
        cap(_hair_cap(F, sd, 4, 2, 3, fr))
    elif style == 'balding':
        for s_ in (-1, 1):   # side tufts over the ears, a bare dome
            pts = [(s_ * (a + 2), -0.3 * b), (s_ * (a + 4), 0.02 * b), (s_ * (a - 1), 0.24 * b), (s_ * (a - 8), 0.14 * b),
                   (s_ * (a - 6), -0.18 * b)]
            shape(ctx, lambda pts=pts: (ctx.new_path(), smooth_path(ctx, pts, closed=True), ctx.close_path()), hair, rim=rimc, rimw=3, lw=2.6)
        ctx.set_source_rgba(*WL, 0.75); ctx.set_line_width(2.4)
        ctx.new_path(); ctx.arc(-a * 0.25, -b * 0.55, b * 0.3, math.pi * 1.1, math.pi * 1.5); ctx.stroke()
        ctx.set_source_rgba(*dark(L.hair, 0.8), 0.9); ctx.set_line_width(1.5)
        for k in range(3):
            ctx.move_to(-6 + 6 * k, -b + 1); ctx.curve_to(-4 + 6 * k, -b - 7, 2 + 6 * k, -b - 8, 4 + 6 * k, -b - 3); ctx.stroke()
    elif style == 'bald':
        ctx.set_source_rgba(*WL, 0.75); ctx.set_line_width(2.4)
        ctx.new_path(); ctx.arc(-a * 0.25, -b * 0.5, b * 0.32, math.pi * 1.1, math.pi * 1.5); ctx.stroke()

def hood_back(ctx, F, L, sd):
    pts = contour(F, sd, grow=12)
    shape(ctx, lambda: (_poly(ctx, [(x, y + 2) for x, y in pts])), L.tunic_shade, rim=dark(L.tunic_shade, 0.8), rimw=5, lw=2.8)

def hood_front(ctx, F, L, sd):
    g = head_geom(F, sd); a, b = g['a'], g['b']
    outer = _arc_pts(contour(F, sd, grow=9), 14, lower=False)
    inner = [(-a + 2, 14), (-a * 0.85, -0.5 * b), (0, -b + 12), (a * 0.85, -0.5 * b), (a - 2, 14)]
    shape(ctx, lambda: (ctx.new_path(), smooth_path(ctx, outer + inner, closed=True), ctx.close_path()), L.tunic, rim=L.tunic_shade, rimw=5, lw=2.8, hi=WL)

# ---------------------------------------------------------------- beard and moustache
def _beard_pts(F, sd, style, my, ny):
    g = head_geom(F, sd); a, b = g['a'], g['b']
    pts = contour(F, sd)
    yc = F.eye_y + 0.30 * b                       # where the beard meets the cheek
    low = _arc_pts(pts, yc, lower=True)
    drop = dict(full=12, short=4, long=44, forked=38, pointed=34, braid=10, stubble=0).get(style, 10)
    thick = dict(full=4, short=2.5, long=5, forked=5, pointed=4, braid=3, stubble=0).get(style, 3)
    out = []
    for x, y in low:
        dn = clamp((y - yc) / max(1.0, b - yc))
        r = math.hypot(x, y) or 1.0
        w = thick * (0.3 + dn)
        X = x + w * x / r; Y = y + w * y / r + drop * dn ** 3.5
        if style in ('pointed', 'long'): X *= 1 - (0.55 if style == 'pointed' else 0.25) * dn ** 2.5
        if style == 'forked' and dn > 0.85 and abs(x) < a * 0.18:
            Y -= 22 * (1 - abs(x) / (a * 0.18))
        out.append((X, Y))
    if style == 'forked':
        out = [(x * (1 - 0.2 * clamp((y - b) / 30)), y) for x, y in out]
    xl = _side_x(pts, yc, -1); xr = _side_x(pts, yc, 1)
    inner = [(xl, yc), (xl * 0.72, yc + 0.18 * b), (-a * 0.42, my - 2), (-a * 0.26, ny + 9), (0, ny + 10),
             (a * 0.26, ny + 9), (a * 0.42, my - 2), (xr * 0.72, yc + 0.18 * b), (xr, yc)]
    return out, inner, yc

def draw_beard(ctx, F, L, sd, style, my, ny, f=0):
    col = F.beard_col or L.hair
    g = head_geom(F, sd); a, b = g['a'], g['b']
    if style == 'stubble':
        out, inner, yc = _beard_pts(F, sd, 'full', my, ny)
        ctx.save(); _poly(ctx, contour(F, sd)); ctx.clip()
        ctx.new_path(); smooth_path(ctx, out + inner, closed=True); ctx.close_path(); ctx.clip()
        ctx.set_source_rgba(*mix(L.skin, col, 0.5), 0.7); ctx.paint()
        ctx.set_source_rgba(*dark(col, 0.9), 0.6)
        for i in range(160):
            x = -a + (i * 37 % 97) / 97 * 2 * a; y = yc + ((i * 53) % 89) / 89 * (b - yc + 4)
            ctx.arc(x, y, 0.75, 0, 6.3); ctx.fill()
        ctx.restore(); return
    if style == 'goatee':
        def mk():
            ctx.new_path(); ctx.move_to(-a * 0.32, my + 6)
            ctx.curve_to(-a * 0.36, b * 0.8, -a * 0.2, b + 14, 0, b + 18)
            ctx.curve_to(a * 0.2, b + 14, a * 0.36, b * 0.8, a * 0.32, my + 6)
            ctx.curve_to(a * 0.15, my + 12, -a * 0.15, my + 12, -a * 0.32, my + 6); ctx.close_path()
        shape(ctx, mk, col, rim=dark(col, 0.75), rimw=3, lw=2.4, hi=WL, hiw=1.4); return
    if style == 'chinstrap':
        pts = contour(F, sd); yc = F.eye_y + 0.1 * b
        outer = [(x * 1.06, y * 1.06 + 2) for x, y in _arc_pts(pts, yc, lower=True)]
        inner = [(x * 0.84, y * 0.86) for x, y in _arc_pts(pts, yc + 6, lower=True)][::-1]
        shape(ctx, lambda: (_poly(ctx, outer + inner)), col, rim=dark(col, 0.75), rimw=3, lw=2.4); return
    if style == 'mutton':
        pts = contour(F, sd); yc = F.eye_y + 0.05 * b
        for s_ in (-1, 1):
            x0 = _side_x(pts, yc, s_)
            def mk(s_=s_, x0=x0):
                ctx.new_path(); ctx.move_to(x0 + s_ * 2, yc)
                ctx.curve_to(x0 + s_ * 5, yc + 0.4 * b, s_ * a * 0.7, b * 0.75, s_ * a * 0.4, my + 2)
                ctx.curve_to(s_ * a * 0.3, my - 6, s_ * a * 0.55, yc + 0.2 * b, x0 - s_ * 8, yc - 2); ctx.close_path()
            shape(ctx, mk, col, rim=dark(col, 0.75), rimw=3, lw=2.4, hi=WL, hiw=1.4)
        return
    out, inner, yc = _beard_pts(F, sd, style, my, ny)
    path = out + inner                # right cheek .. chin .. left cheek, then back over the lip to the right
    shape(ctx, lambda: (ctx.new_path(), smooth_path(ctx, path, closed=True), ctx.close_path()), col, rim=dark(col, 0.72), rimw=4, lw=2.6, hi=WL, hiw=1.5)
    # strands: a few cut lines in the rim colour, following the beard down
    ctx.save(); ctx.new_path(); smooth_path(ctx, path, closed=True); ctx.close_path(); ctx.clip()
    ctx.set_source_rgba(*dark(col, 0.62), 0.9); ctx.set_line_width(1.5); ctx.set_line_cap(cairo.LINE_CAP_ROUND)
    bot = max(p[1] for p in out)
    for k in (-2, -1, 1, 2):
        x = k * a * 0.22
        ctx.move_to(x * 1.05, my + 12); ctx.curve_to(x * 1.1, (my + bot) / 2, x * 0.9, bot - 10, x * 0.7, bot - 4); ctx.stroke()
    if style == 'braid':
        pass
    ctx.restore(); ctx.set_line_cap(cairo.LINE_CAP_BUTT)
    if style == 'braid':
        for i in range(4):
            y = b + 2 + i * 11
            shape(ctx, lambda y=y, i=i: ellipse(ctx, 0, y, 9 - i, 7), col, rim=dark(col, 0.72), rimw=3, lw=2.2)
        shape(ctx, lambda: (ctx.new_path(), ctx.rectangle(-5, b + 40, 10, 5)), hexgold(), lw=1.8)

def hexgold(): return (0.79, 0.56, 0.18)

def lip_patch(ctx, L, my, w):
    shape(ctx, lambda: ellipse(ctx, 0, my + 2, 12 * w, 8.5), L.skin, rim=dark(L.skin, 0.86), rimw=2, lw=1.6)

def draw_mustache(ctx, F, L, sd, style, my, f=0):
    col = F.beard_col or L.hair
    g = head_geom(F, sd); a = g['a']; y = my - 5
    if style == 'pencil':
        ctx.set_source_rgb(*col); ctx.set_line_width(2.4)
        ctx.move_to(-10, y); ctx.curve_to(-4, y - 2, 4, y - 2, 10, y); ctx.stroke(); return
    def mk():
        ctx.new_path()
        if style == 'thin':
            ctx.move_to(0, y - 4); ctx.curve_to(6, y - 6, 12, y - 3, 14, y + 2); ctx.curve_to(8, y, 4, y + 1, 0, y + 1)
            ctx.curve_to(-4, y + 1, -8, y, -14, y + 2); ctx.curve_to(-12, y - 3, -6, y - 6, 0, y - 4)
        elif style == 'walrus':
            ctx.move_to(0, y - 7); ctx.curve_to(10, y - 9, 20, y - 4, 22, y + 9); ctx.curve_to(15, y + 6, 8, y + 6, 0, y + 4)
            ctx.curve_to(-8, y + 6, -15, y + 6, -22, y + 9); ctx.curve_to(-20, y - 4, -10, y - 9, 0, y - 7)
        elif style == 'handlebar':
            ctx.move_to(0, y - 5); ctx.curve_to(8, y - 7, 16, y - 2, 22, y - 2); ctx.curve_to(27, y - 3, 29, y - 9, 26, y - 12)
            ctx.curve_to(30, y - 9, 30, y + 1, 22, y + 3); ctx.curve_to(14, y + 3, 6, y + 2, 0, y + 1)
            ctx.curve_to(-6, y + 2, -14, y + 3, -22, y + 3); ctx.curve_to(-30, y + 1, -30, y - 9, -26, y - 12)
            ctx.curve_to(-29, y - 9, -27, y - 3, -22, y - 2); ctx.curve_to(-16, y - 2, -8, y - 7, 0, y - 5)
        elif style == 'chevron':
            ctx.move_to(0, y - 7); ctx.line_to(15, y - 5); ctx.line_to(18, y + 4); ctx.line_to(0, y + 2)
            ctx.line_to(-18, y + 4); ctx.line_to(-15, y - 5)
        elif style == 'droopy':
            ctx.move_to(0, y - 5); ctx.curve_to(10, y - 6, 16, y - 1, 18, y + 8); ctx.line_to(17, y + 22)
            ctx.curve_to(13, y + 20, 13, y + 8, 10, y + 3); ctx.curve_to(6, y + 2, 2, y + 2, 0, y + 2)
            ctx.curve_to(-2, y + 2, -6, y + 2, -10, y + 3); ctx.curve_to(-13, y + 8, -13, y + 20, -17, y + 22)
            ctx.line_to(-18, y + 8); ctx.curve_to(-16, y - 1, -10, y - 6, 0, y - 5)
        ctx.close_path()
    shape(ctx, mk, col, rim=dark(col, 0.75), rimw=2.5, lw=2.2, hi=WL, hiw=1.2)

# ---------------------------------------------------------------- eyes, brows, nose
def draw_eye(ctx, ex, ey, P, L, F, lx, ly, f, spin, base_eye):
    st = F.eyes; k = F.eye_size
    if st == 'round':
        P = dict(P); P['eyes'] = max(P['eyes'], 0.35)
    if st == 'beady':
        bk = clamp(P['blink'])
        if bk < 0.75 and P['eyes'] < 0.05 and P['dizzy'] < 0.5:
            ctx.save(); ctx.translate(ex + lx * 0.7, ey + ly * 0.7 + 1.5 * bk); ctx.scale(1, 1 - bk); ctx.arc(0, 0, 3.2 * k, 0, 6.3); ctx.restore()
            ctx.set_source_rgb(*INK); ctx.fill()
            if bk > 0.25:
                ctx.set_line_width(2.0); ctx.move_to(ex - 5 * k, ey - 3 * k + 4 * bk); ctx.line_to(ex + 5 * k, ey - 3 * k + 4 * bk); ctx.stroke()
            return
    ctx.save(); ctx.translate(ex, ey); ctx.scale(k, k); ctx.translate(-ex, -ey)
    base_eye(ctx, ex, ey, P, L, lx, ly, f, spin)
    ctx.restore()
    bk = clamp(P['blink']); wide = clamp(P['eyes'])
    if bk >= 0.25 or P['dizzy'] > 0.5: return      # mid-blink: the base eye's lid line does the work
    if st == 'lidded' and wide < 0.3:
        # a heavy upper lid: skin over the top of the pupil, an ink lid line (the deadpan eye)
        lid = 0.45 * (1 - wide / 0.3)
        ctx.save(); ctx.new_path(); ctx.rectangle(ex - 9 * k, ey - 9 * k, 18 * k, 9 * k * (lid / 0.45) + 2.5 * k - 2)
        ctx.set_source_rgb(*L.skin); ctx.fill(); ctx.restore()
        ctx.set_source_rgb(*INK); ctx.set_line_width(2.3); ctx.move_to(ex - 7.5 * k, ey - 1.5 * k + 2.5 * (1 - lid / 0.45))
        ctx.line_to(ex + 7.5 * k, ey - 1.5 * k + 2.5 * (1 - lid / 0.45)); ctx.stroke()
    elif st == 'narrow' and wide < 0.3:
        for s_ in (-1, 1):
            ctx.save(); ctx.new_path(); ctx.rectangle(ex - 9 * k, ey + (-10 if s_ < 0 else 2.2) * k, 18 * k, 8 * k)
            ctx.set_source_rgb(*L.skin); ctx.fill(); ctx.restore()
        ctx.set_source_rgb(*INK); ctx.set_line_width(2.2)
        ctx.move_to(ex - 7 * k, ey - 1.5 * k); ctx.curve_to(ex - 2, ey - 3.5 * k, ex + 2, ey - 3.5 * k, ex + 7 * k, ey - 1.5 * k); ctx.stroke()
    elif st == 'tired':
        ctx.set_source_rgba(*dark(L.skin, 0.62), 0.9); ctx.set_line_width(1.5)
        ctx.move_to(ex - 6 * k, ey + 7 * k); ctx.curve_to(ex - 2, ey + 10 * k, ex + 2, ey + 10 * k, ex + 6 * k, ey + 7 * k); ctx.stroke()

def draw_brows(ctx, F, L, P, gap, ey):
    br, bt = P['brow'], P['brow_tilt']
    st = F.brows
    col = F.brow_col or (INK if st in ('thin', 'arched') else L.hair)
    for side in (-1, 1):
        ex = gap * side
        y_in = ey - 13 - br + 4 * bt; y_out = ey - 14 - br - 3 * bt
        if st == 'angry': y_in += 3; y_out -= 2
        if st in ('thin', 'arched', 'angry') and st != 'angry':
            ctx.set_source_rgb(*col); ctx.set_line_width(2.2)
            ctx.move_to(ex - 7 * side, y_in)
            if st == 'arched': ctx.curve_to(ex - 2 * side, y_in - 6, ex + 4 * side, y_out - 6, ex + 8 * side, y_out + 1)
            else: ctx.line_to(ex + 7 * side, y_out)
            ctx.stroke(); continue
        w_in, w_out = dict(thick=(3.4, 2.4), bushy=(5.0, 4.0), angry=(3.6, 2.0), unibrow=(3.6, 3.0)).get(st, (3, 2))
        x0, x1 = ex - 8 * side, ex + 8 * side
        if st == 'unibrow': x0 = 0
        def mk(x0=x0, x1=x1, y_in=y_in, y_out=y_out, w_in=w_in, w_out=w_out):
            ctx.new_path(); ctx.move_to(x0, y_in - w_in); ctx.curve_to((x0 + x1) / 2, y_in - w_in - 3, (x0 + x1) / 2, y_out - w_out - 3, x1, y_out - w_out * 0.5)
            ctx.line_to(x1, y_out + w_out * 0.5); ctx.curve_to((x0 + x1) / 2, y_out + w_out - 1, (x0 + x1) / 2, y_in + w_in - 1, x0, y_in + w_in); ctx.close_path()
        shape(ctx, mk, col, lw=1.6)
        if st == 'bushy':
            ctx.set_source_rgb(*dark(col, 0.6)); ctx.set_line_width(1.2)
            for t in (0.25, 0.5, 0.75):
                x = x0 + (x1 - x0) * t; y = y_in + (y_out - y_in) * t
                ctx.move_to(x, y + 2); ctx.line_to(x + 3 * side, y - 4); ctx.stroke()

def draw_nose(ctx, F, L, sd, nx, ny):
    st = F.nose
    if st == 'tick':
        ctx.set_source_rgba(*dark(L.skin, 0.62), 0.9); ctx.set_line_width(1.8)
        ctx.move_to(nx + sd * 1.5, ny - 7); ctx.curve_to(nx + sd * 4, ny - 2, nx + sd * 2, ny, nx - sd * 1.5, ny); ctx.stroke()
    elif st == 'button':
        shape(ctx, lambda: ellipse(ctx, nx + sd * 1, ny - 2, 4.5, 3.8), dark(L.skin, 0.9), lw=1.6)
    elif st == 'bulb':
        shape(ctx, lambda: ellipse(ctx, nx + sd * 1.5, ny - 2, 8, 7), mix(dark(L.skin, 0.94), (0.85, 0.42, 0.40), 0.18),
              rim=dark(L.skin, 0.84), rimw=2.5, lw=2.0, hi=WL, hiw=1.2)
    elif st == 'long':
        def mk():
            ctx.new_path(); ctx.move_to(nx - sd * 1, ny - 14); ctx.curve_to(nx + sd * 4, ny - 8, nx + sd * 10, ny - 1, nx + sd * 6, ny + 2)
            ctx.curve_to(nx + sd * 3, ny + 3, nx - sd * 2, ny + 2, nx - sd * 3, ny - 1)
        mk(); ctx.set_source_rgb(*dark(L.skin, 0.92)); ctx.fill_preserve()
        ctx.set_source_rgba(*dark(L.skin, 0.55), 1); ctx.set_line_width(1.8); ctx.stroke()
    elif st == 'broad':
        ctx.set_source_rgba(*dark(L.skin, 0.6), 0.95); ctx.set_line_width(1.9)
        ctx.move_to(nx - 7, ny - 3); ctx.curve_to(nx - 8, ny + 3, nx - 2, ny + 2, nx, ny + 1)
        ctx.curve_to(nx + 2, ny + 2, nx + 8, ny + 3, nx + 7, ny - 3); ctx.stroke()
    elif st == 'pointy':
        ctx.set_source_rgba(*dark(L.skin, 0.6), 0.95); ctx.set_line_width(1.8)
        ctx.move_to(nx, ny - 9); ctx.line_to(nx + sd * 5, ny + 1); ctx.line_to(nx - sd * 1, ny + 1); ctx.stroke()

def draw_lines(ctx, F, L, sd, gap, ey, my, a, b):
    if F.lines <= 0: return
    ctx.set_source_rgba(*dark(L.skin, 0.66), 0.85); ctx.set_line_width(1.4); ctx.set_line_cap(cairo.LINE_CAP_ROUND)
    for k in range(F.lines + 1):         # forehead
        y = ey - 25 - 5 * k
        if -y > b * 0.85: break
        ctx.move_to(-10 + 2 * k, y); ctx.curve_to(-4, y - 2, 4, y - 2, 10 - 2 * k, y); ctx.stroke()
    for s_ in (-1, 1):                   # crow's feet
        x = s_ * (gap + 10)
        ctx.move_to(x, ey - 2); ctx.line_to(x + s_ * 4, ey - 4); ctx.stroke()
        if F.lines > 1: ctx.move_to(x, ey + 2); ctx.line_to(x + s_ * 4, ey + 3); ctx.stroke()
        if F.lines > 1:                  # lines beside the mouth
            ctx.move_to(s_ * 13, my - 12); ctx.curve_to(s_ * 17, my - 5, s_ * 16, my + 2, s_ * 13, my + 6); ctx.stroke()
    ctx.set_line_cap(cairo.LINE_CAP_BUTT)

def draw_ears(ctx, F, L, sd):
    pts = contour(F, sd)
    for s_ in (-1, 1):
        x = _side_x(pts, 2, s_)
        shape(ctx, lambda x=x, s_=s_: ellipse(ctx, x - s_ * 1.5, 3, 6, 8.5), L.skin, rim=dark(L.skin, 0.85), rimw=3, lw=2.4)
        ctx.set_source_rgba(*dark(L.skin, 0.65), 0.9); ctx.set_line_width(1.4)
        ctx.new_path(); ctx.arc(x - s_ * 0.5, 3, 3.4, -1.2 if s_ > 0 else 1.9, 1.2 if s_ > 0 else 4.4); ctx.stroke()

def draw_mark(ctx, F, L, sd, gap, ey, my, a, b):
    m = F.mark
    if m == 'scar':
        x0 = -sd * (gap + 2)
        ctx.set_source_rgba(0.72, 0.36, 0.36, 0.9); ctx.set_line_width(2.6)
        ctx.move_to(x0 - 4, ey - 14); ctx.line_to(x0 + 4, ey + 14); ctx.stroke()
        ctx.set_source_rgb(*INK); ctx.set_line_width(1.3)
        for t in (0.25, 0.5, 0.75):
            x = x0 - 4 + 8 * t; y = ey - 14 + 28 * t
            ctx.move_to(x - 3, y + 1); ctx.line_to(x + 3, y - 1); ctx.stroke()
    elif m == 'mole':
        ctx.set_source_rgb(*dark(L.skin, 0.45)); ctx.arc(sd * 14, my - 7, 2.0, 0, 6.3); ctx.fill()
    elif m == 'freckles':
        ctx.set_source_rgba(*dark(L.skin, 0.62), 0.85)
        for s_ in (-1, 1):
            for dx, dy in ((0, 0), (5, 3), (-4, 4), (2, 7)):
                ctx.arc(s_ * (gap + 3) + dx, ey + 12 + dy, 1.2, 0, 6.3); ctx.fill()
    elif m == 'patch':
        ex = -sd * gap
        ctx.set_source_rgb(*INK); ctx.set_line_width(2.0)
        ctx.move_to(-a - 2, ey - 16); ctx.line_to(a + 2, ey - 6 if sd > 0 else ey - 22); ctx.stroke()
        shape(ctx, lambda: ellipse(ctx, ex, ey + 1, 9.5, 8), INK, lw=1.8)

def draw_glasses(ctx, F, L, gap, ey):
    col = F.glasses_col or INK
    ctx.set_source_rgba(*WL, 0.28)
    for s_ in (-1, 1):
        if F.glasses == 'round': ctx.arc(s_ * gap, ey, 10.5, 0, 6.3)
        else: ctx.rectangle(s_ * gap - 11, ey - 8, 22, 16)
        ctx.fill()
    ctx.set_source_rgb(*col); ctx.set_line_width(2.3)
    for s_ in (-1, 1):
        ctx.new_path()
        if F.glasses == 'round': ctx.arc(s_ * gap, ey, 10.5, 0, 6.3)
        else: ctx.rectangle(s_ * gap - 11, ey - 8, 22, 16)
        ctx.stroke()
    ctx.move_to(-gap + 10.5, ey - 1); ctx.curve_to(-3, ey - 5, 3, ey - 5, gap - 10.5, ey - 1); ctx.stroke()
    ctx.set_source_rgba(*WL, 0.85); ctx.set_line_width(1.6)
    for s_ in (-1, 1):
        ctx.move_to(s_ * gap - 6, ey - 4); ctx.line_to(s_ * gap - 2, ey - 7); ctx.stroke()

# ---------------------------------------------------------------- the whole head
def draw_head(ctx, P, L, F, sd, f, base_eye, mouth_fn, extras_fn=None):
    """Draws the head in head space (centre at 0, 0). Returns dict(a, b, mouth=(x, y))."""
    g = head_geom(F, sd); a, b = g['a'], g['b']
    style = F.hair if F.hair is not None else L.hair_style
    pts = contour(F, sd)
    if style == 'hood': hood_back(ctx, F, L, sd)
    if F.ears and style not in ('hood', 'long'): draw_ears(ctx, F, L, sd)
    shape(ctx, lambda: _poly(ctx, pts), L.skin, rim=dark(L.skin, 0.88), rimw=5, lw=3)
    ctx.save(); _poly(ctx, pts); ctx.clip()                 # one shade cut on the far side of the face
    ctx.new_path(); ctx.save(); ctx.translate(-sd * (a + 18), 10); ctx.scale(a * 0.95, b * 0.95); ctx.arc(0, 0, 1, 0, 6.3); ctx.restore()
    ctx.set_source_rgb(*dark(L.skin, 0.86)); ctx.fill(); ctx.restore()
    sh = F.shift * sd
    gap, ey = F.eye_gap, F.eye_y
    my = F.mouth_y; ny = (ey + my) / 2 + 3
    if L.cheek is not None and not L.beard:
        for cx in (-gap - 7, gap + 7):
            ctx.set_source_rgba(*L.cheek, 0.85); ctx.arc(cx + sh, ey + 15, 7.0, 0, 6.3); ctx.fill()
    draw_lines(ctx, F, L, sd, gap, ey, my, a, b)
    draw_mark(ctx, F, L, sd, gap, ey, my, a, b) if F.mark in ('scar', 'freckles') else None
    beard_style = F.beard if F.beard not in (None, 'none') else 'full'
    has_beard = bool(L.beard)
    if has_beard:
        draw_beard(ctx, F, L, sd, beard_style, my, ny, f)
    if style not in ('hood',):
        draw_hair(ctx, F, L, sd, style)
    else:
        hood_front(ctx, F, L, sd)
    ctx.save(); ctx.translate(sh, 0)
    lk = P['look'] if P['look'] is not None else (1.2 * sd, 0.0)
    lx, ly = lk
    for ex in (-gap, gap):
        draw_eye(ctx, ex, ey, P, L, F, lx, ly, f, 1 if ex < 0 else -1, base_eye)
    draw_brows(ctx, F, L, P, gap, ey)
    draw_nose(ctx, F, L, sd, 0, ny)
    if has_beard and beard_style not in ('stubble', 'goatee', 'chinstrap', 'mutton'):
        lip_patch(ctx, L, my, F.mouth_w * (1.0 + 0.3 * clamp(P['mouth'] or 0.0)))
    if F.glasses: draw_glasses(ctx, F, L, gap, ey)
    if F.mark in ('mole', 'patch'): draw_mark(ctx, F, L, sd, gap, ey, my, a, b)
    if extras_fn: extras_fn(gap, ey)
    if L.mouth:
        mouth_fn(my)
    if F.mustache not in (None, 'none'):
        draw_mustache(ctx, F, L, sd, F.mustache, my, f)
    ctx.restore()
    return dict(a=a, b=b, mouth=(sh, my), eye_gap=gap, eye_y=ey)
