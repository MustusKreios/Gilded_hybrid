"""Reusable set-dressing builders for Gilded Hybrid sets (sets v2).

A set reads as a real place when it is full: goods packed on shelves, things hanging from the
ceiling, stuff on the floor, posters on the walls, a foreground object near the lens. These
builders add those pieces to a gl3d.Builder in a few lines each. Every one takes a numpy
Generator (rng) where it scatters, so the same seed always builds the same set.

    from hybrid.gl3d import Builder
    from hybrid import props
    b = Builder(); rng = np.random.default_rng(4)
    props.shelf_unit(b, -1.9, 1.9, 0.30, 2.6, -3.0, levels=(0.55, 1.0, 1.45, 1.9, 2.35), rng=rng)
    props.sack(b, 1.2, 0.0, 0.6, rng=rng)

Colours come from the Gilded pigments in PIG (all from style/STYLE.md); pass your own Mat to change one.
"""
import math
import numpy as np
from .gl3d import Mat, KIND_EMISSIVE, rot_y, rot_x, rot_z, translate

PIG = dict(
    vermilion='c8321f', coral='ff5770', peach='ffbc84', rose='d97a8a', magenta='ed278f', verd='3f8f7a',
    azure='4f86cf', lapis='27398a', lemon='f3e27a', vellum='efe2c4', straw='d9b968', olive='8a8a4a',
    ochre='c9902f', umber='6b4524', ink='2a1a10', lilac='9c97b3', sage='7d9466', terracotta='b5562e',
    cream='f4ecd6', bole='7e2a18',
)
def M(name, pattern=None, shade=None):
    return Mat(PIG.get(name, name), shade, pattern=pattern)

GOODS = ['vermilion', 'coral', 'azure', 'lapis', 'verd', 'lemon', 'magenta', 'peach', 'straw', 'vellum', 'ochre']
GLASS = Mat('d6e2d4', 'aebfb4')

def _pick(rng, names):
    return names[int(rng.integers(0, len(names)))]

# ---------------------------------------------------------------- goods
def jar(b, x, y, z, r=0.085, h=0.22, fill=None, lid='vermilion', rng=None):
    """A glass candy jar with coloured sweets and a lid."""
    fill = fill or (_pick(rng, GOODS) if rng is not None else 'coral')
    b.cylinder(x, y, z, r, h, GLASS, segs=20)
    b.cylinder(x, y + 0.005, z, r * 0.84, h * 0.68, M(fill), segs=20)
    b.cylinder(x, y + h, z, r * 0.82, h * 0.2, M(lid), segs=20)
    return 2 * r + 0.02

def big_jar(b, x, y, z, rng, r=0.13, h=0.34):
    """The big plastic 'garapon' on the counter: wide body, coloured lid, sweets inside."""
    b.cylinder(x, y, z, r, h, GLASS, segs=24)
    b.cylinder(x, y + 0.01, z, r * 0.86, h * 0.6, M(_pick(rng, GOODS)), segs=24)
    b.cylinder(x, y + h, z, r * 0.72, 0.03, GLASS, segs=24, r_top=r * 0.66)
    b.cylinder(x, y + h + 0.03, z, r * 0.72, 0.06, M(_pick(rng, ['vermilion', 'azure', 'verd', 'lemon'])), segs=24)
    return 2 * r + 0.03

def box_goods(b, x, y, z, w, h, d, colour):
    """A product box with a printed label band."""
    b.box(x, y, z, x + w, y + h, z + d, M(colour, 'label'))
    return w + 0.012

def cans(b, x, y, z, rng, n=3, r=0.045, h=0.12, colour=None, stack=1):
    colour = colour or _pick(rng, ['vermilion', 'lapis', 'lemon', 'verd', 'vellum', 'azure'])
    for k in range(stack):
        for j in range(n - k):
            b.cylinder(x + r + j * (2 * r + 0.006) + k * r, y + k * h, z, r, h, M(colour, 'label'), segs=14)
    return n * (2 * r + 0.006) + 0.02

def bottles(b, x, y, z, rng, n=4, r=0.032, h=0.2, colour=None):
    """Soft-drink or soy-sauce bottles: body, neck and cap."""
    colour = colour or _pick(rng, ['verd', 'umber', 'vermilion', 'azure', 'olive'])
    for j in range(n):
        cx = x + r + j * (2 * r + 0.008)
        b.cylinder(cx, y, z, r, h * 0.62, M(colour, 'label'), segs=14)
        b.cylinder(cx, y + h * 0.62, z, r, h * 0.26, M(colour), segs=14, r_top=r * 0.38)
        b.cylinder(cx, y + h * 0.88, z, r * 0.4, h * 0.12, M('vellum'), segs=10)
    return n * (2 * r + 0.008) + 0.02

def sachet_stack(b, x, y, z, rng, w=0.18, d=0.14):
    """A loose pile of flat sachets / small packs."""
    yy = y
    for k in range(int(rng.integers(3, 6))):
        t = 0.018 + 0.01 * rng.random()
        dx = (rng.random() - 0.5) * 0.03
        b.box(x + dx, yy, z, x + dx + w, yy + t, z + d, M(_pick(rng, GOODS)))
        yy += t
    return w + 0.02

def fill_shelf(b, x0, x1, y, z_back, depth, rng, tall=0.4):
    """Pack one shelf from x0 to x1 with a random mix of goods, front edge at z_back + depth."""
    x = x0 + 0.02
    zc = z_back + depth * 0.55
    while x < x1 - 0.12:
        k = int(rng.integers(0, 6)); room = x1 - x
        if k == 0 and room > 0.2:
            x += jar(b, x + 0.09, y, zc, rng=rng, h=min(tall * 0.62, 0.24))
        elif k == 1 and room > 0.2:
            w = float(rng.uniform(0.12, 0.22)); h = float(rng.uniform(0.15, tall))
            x += box_goods(b, x, y, z_back + 0.03, min(w, room - 0.02), h, depth * 0.8, _pick(rng, GOODS))
        elif k == 2 and room > 0.3:
            x += cans(b, x, y, zc, rng, n=int(rng.integers(2, 4)), stack=1 + int(rng.random() < 0.4))
        elif k == 3 and room > 0.3:
            x += bottles(b, x, y, zc, rng, n=int(rng.integers(2, 5)), h=min(tall * 0.75, 0.24))
        elif k == 4 and room > 0.22:
            x += sachet_stack(b, x, y, z_back + 0.04, rng, w=min(0.2, room - 0.02), d=depth * 0.7)
        else:
            x += 0.04

def shelf_unit(b, x0, x1, depth, top, z_back, levels, rng, wood=None, back=None, fill=True):
    """A wooden shelf unit against a wall: uprights, plank shelves with front lips, packed goods."""
    wood = wood or M('umber', 'planks')
    lip = M('ochre')
    for xs in (x0 - 0.05, x1):
        b.box(xs, 0.0, z_back, xs + 0.05, top, z_back + depth, wood)
    if back is not None:
        b.box(x0, 0.0, z_back, x1, top, z_back + 0.015, back)
    for i, y in enumerate(levels):
        b.box(x0, y - 0.035, z_back, x1, y, z_back + depth, wood)
        b.box(x0, y - 0.06, z_back + depth - 0.012, x1, y + 0.01, z_back + depth + 0.008, lip)
        if fill and i + 1 < len(levels):
            fill_shelf(b, x0, x1, y, z_back, depth, rng, tall=min(0.42, levels[i + 1] - y - 0.08))
        elif fill:
            fill_shelf(b, x0, x1, y, z_back, depth, rng, tall=min(0.42, top - y - 0.04))

def sachet_strips(b, x0, x1, y_top, z, rng, n=None, length=4, gap=None, skip=None):
    """Hanging strips of snack and shampoo sachets on a rod: the sari-sari signature."""
    b.box(x0, y_top, z - 0.015, x1, y_top + 0.025, z + 0.015, M('ink'))
    n = n or max(2, int((x1 - x0) / 0.2))
    for i, x in enumerate(np.linspace(x0 + 0.1, x1 - 0.1, n)):
        if skip and skip[0] < x < skip[1]: continue
        c = M(_pick(rng, ['coral', 'peach', 'magenta', 'lemon', 'azure', 'verd', 'vermilion']), 'label')
        L = length - int(rng.integers(0, 2))
        for j in range(L):
            y1 = y_top - j * 0.17
            sw = (rng.random() - 0.5) * 0.12
            xf = translate(x, y1, z) @ rot_z(sw * 0.3) @ rot_y(sw)
            b.box(-0.065, -0.155, -0.004, 0.065, 0.0, 0.004, c, xf=xf)

def hanging_bags(b, x0, x1, y_top, z, rng, n=5):
    """Clear bags of chips / bread clipped on a line, puffed shapes."""
    b.box(x0, y_top, z - 0.008, x1, y_top + 0.012, z + 0.008, M('ink'))
    for x in np.linspace(x0 + 0.12, x1 - 0.12, n):
        col = _pick(rng, ['lemon', 'straw', 'peach', 'coral'])
        tw = (rng.random() - 0.5) * 0.5
        xf = translate(x, y_top - 0.03, z) @ rot_y(tw)
        b.box(-0.075, -0.26, -0.035, 0.075, 0.0, 0.035, M(col, 'label'), xf=xf)          # the bag
        b.box(-0.08, -0.035, -0.012, 0.08, 0.0, 0.012, M('vermilion'), xf=xf)          # its clip

# ---------------------------------------------------------------- furniture and street things
def crate(b, x, y, z, w=0.45, h=0.28, d=0.32, colour='vermilion', bottles_in=True, rng=None):
    """A plastic soft-drink crate with slatted sides, bottles standing in it."""
    c = M(colour)
    b.box(x, y, z, x + w, y + 0.03, z + d, c)
    for xs in (x, x + w - 0.025):
        b.box(xs, y, z, xs + 0.025, y + h, z + d, c)
    for zs in (z, z + d - 0.025):
        b.box(x, y, zs, x + w, y + 0.05, zs + 0.025, c)
        b.box(x, y + h - 0.05, zs, x + w, y + h, zs + 0.025, c)
        for k in range(1, 4):
            xx = x + w * k / 4
            b.box(xx - 0.012, y, zs, xx + 0.012, y + h, zs + 0.025, c)
    if bottles_in:
        bc = M(rng.choice(['verd', 'umber']) if rng is not None else 'umber')
        for i in range(4):
            for j in range(3):
                cx = x + w * (i + 0.5) / 4; cz = z + d * (j + 0.5) / 3
                b.cylinder(cx, y + 0.03, cz, 0.028, h * 0.75, bc, segs=10)
                b.cylinder(cx, y + 0.03 + h * 0.75, cz, 0.028, 0.12, bc, segs=10, r_top=0.011)
                b.cylinder(cx, y + h * 0.75 + 0.15, cz, 0.012, 0.02, M('vellum'), segs=8)

def sack(b, x, y, z, rng=None, colour='vellum'):
    """A rice sack, slumped, with a printed stripe and a rolled top."""
    b.sphere(x, y + 0.26, z, 0.24, 0.27, 0.19, M(colour, 'cloth'), segs=16, rings=10)
    b.cylinder(x, y + 0.44, z, 0.17, 0.12, M(colour, 'cloth'), segs=16, r_top=0.12)
    b.cylinder(x, y + 0.2, z, 0.242, 0.06, M('vermilion'), segs=16, cap=False)

def stool(b, x, y, z, colour='vermilion', h=0.45, r=0.17):
    """A plastic stool: round top, four splayed legs."""
    c = M(colour)
    b.cylinder(x, y + h - 0.03, z, r, 0.03, c, segs=22)
    for a in range(4):
        ang = math.pi / 4 + a * math.pi / 2
        lx, lz = x + 0.12 * math.cos(ang), z + 0.12 * math.sin(ang)
        xf = translate(lx, y, lz) @ rot_z(-0.12 * math.cos(ang)) @ rot_x(0.12 * math.sin(ang))
        b.box(-0.022, 0, -0.022, 0.022, h - 0.03, 0.022, c, xf=xf)

def plant_pot(b, x, y, z, rng, scale=1.0, pot='terracotta'):
    """A potted plant: tapered pot, a clump of leaves."""
    s = scale
    b.cylinder(x, y, z, 0.16 * s, 0.3 * s, M(pot), r_top=0.2 * s, segs=20)
    b.cylinder(x, y + 0.3 * s, z, 0.21 * s, 0.04 * s, M(pot), segs=20)
    for i in range(9):
        a = i / 9 * 2 * math.pi + rng.random() * 0.4
        rr = 0.08 + 0.06 * rng.random()
        b.sphere(x + rr * s * math.cos(a), y + (0.42 + 0.14 * rng.random()) * s, z + rr * s * math.sin(a),
                 0.07 * s, (0.22 + 0.1 * rng.random()) * s, 0.07 * s, M('verd' if i % 3 else 'olive'), segs=8, rings=6)

def wall_clock(b, x, y, z, r=0.14):
    b.cylinder(0, 0, 0, r, 0.04, M('vellum'), segs=24, xf=translate(x, y, z) @ rot_x(math.pi / 2))
    b.cylinder(0, 0, 0, r + 0.015, 0.03, M('vermilion'), segs=24, cap=False, xf=translate(x, y, z - 0.005) @ rot_x(math.pi / 2))
    b.box(x - 0.006, y, z + 0.04, x + 0.006, y + r * 0.7, z + 0.05, M('ink'))
    b.box(x, y - 0.006, z + 0.04, x + r * 0.5, y + 0.006, z + 0.05, M('ink'))

def wall_fan(b, x, y, z):
    """An electric fan on a wall bracket: motor, cage, blades."""
    b.box(x - 0.06, y - 0.1, z, x + 0.06, y + 0.1, z + 0.03, M('vellum'))
    b.cylinder(0, 0, 0, 0.07, 0.16, M('vellum'), segs=16, xf=translate(x, y, z + 0.03) @ rot_x(math.pi / 2))
    b.cylinder(0, 0, 0, 0.23, 0.1, M('azure', 'metal'), segs=28, cap=False, xf=translate(x, y, z + 0.17) @ rot_x(math.pi / 2))
    for a in range(3):
        xf = translate(x, y, z + 0.22) @ rot_z(a * 2.094 + 0.3)
        b.box(0.0, -0.05, -0.005, 0.2, 0.05, 0.005, M('azure'), xf=xf)

def cable(b, a, c, sag=0.4, n=14, r=0.012, mat=None):
    """A drooping electric cable from point a to point c."""
    mat = mat or M('ink')
    a = np.asarray(a, float); c = np.asarray(c, float)
    pts = [a + (c - a) * t - np.array([0, sag * 4 * t * (1 - t), 0]) for t in np.linspace(0, 1, n + 1)]
    for p, q in zip(pts[:-1], pts[1:]):
        d = q - p; L = float(np.linalg.norm(d)); x = d / L
        y = np.cross((0.0, 0.0, 1.0), x) if abs(x[2]) < 0.9 else np.cross((1.0, 0.0, 0.0), x)
        y /= np.linalg.norm(y); z = np.cross(x, y)
        xf = np.eye(4); xf[:3, 0] = x; xf[:3, 1] = y; xf[:3, 2] = z; xf[:3, 3] = p
        b.box(0.0, -r, -r, L, r, r, mat, xf=xf)

def power_pole(b, x, z, h=6.6):
    b.cylinder(x, 0.0, z, 0.12, h, M('lilac', 'plaster'), segs=16)
    b.box(x - 0.7, h - 0.9, z - 0.05, x + 0.7, h - 0.8, z + 0.05, M('umber', 'planks'))
    b.cylinder(x + 0.35, h - 1.7, z + 0.2, 0.16, 0.5, M('lilac', 'metal'), segs=16)     # transformer

def corrugated_roof(b, x0, x1, y, z0, z1, drop=0.35, colour='lilac'):
    """A corrugated iron sheet roof sloping toward +z (the street)."""
    tilt = rot_x(math.atan2(drop, z1 - z0))
    xf = translate(0, y, z0) @ tilt
    b.box(x0, -0.03, 0.0, x1, 0.0, math.hypot(drop, z1 - z0), M(colour, 'corrugated'), xf=xf)

# ---------------------------------------------------------------- crowds and armies
def soldier(coat='vermilion', helmet='ochre', weapon='spear', shield_col=None, detail='full', face=+1, h=1.6):
    """One small soldier as a vertex array (base at the origin, facing +x when face=+1, -x when -1):
    a coat, a pale round face, a helmet, and a spear held upright or a round shield held in front.
    detail='low' is a cheap version for crowds far from the lens."""
    from .gl3d import Builder
    b = Builder(); s = h / 1.6
    segs, rings = (7, 4) if detail == 'full' else (5, 3)
    b.box(-0.15 * s, 0.0, -0.11 * s, 0.15 * s, 1.08 * s, 0.11 * s, M(coat), oid=1)
    b.sphere(0, 1.24 * s, 0, 0.16 * s, 0.17 * s, 0.16 * s, M('cream'), segs=segs, rings=rings, oid=2)
    b.cylinder(0, 1.30 * s, 0, 0.175 * s, 0.13 * s, M(helmet), segs=segs, r_top=0.07 * s, oid=3)
    if weapon == 'spear':
        b.box(face * 0.20 * s - 0.016 * s, 0.0, -0.016 * s, face * 0.20 * s + 0.016 * s, 1.9 * s, 0.016 * s, M('umber'), oid=4)
        if detail == 'full':
            b.cylinder(face * 0.20 * s, 1.9 * s, 0.0, 0.045 * s, 0.2 * s, M('lilac'), segs=5, r_top=0.003, oid=5)
    if weapon == 'shield' or shield_col:
        sc = shield_col or coat
        b.cylinder(0, -0.025 * s, 0, 0.26 * s, 0.05 * s, M(sc), segs=12 if detail == 'full' else 8, oid=6,
                   xf=translate(face * 0.19 * s, 0.70 * s, 0) @ rot_z(-face * math.pi / 2))
        if detail == 'full':
            b.cylinder(0, -0.035 * s, 0, 0.08 * s, 0.07 * s, M('cream'), segs=6, oid=7,
                       xf=translate(face * 0.19 * s, 0.70 * s, 0) @ rot_z(-face * math.pi / 2))
    return b.array()

def formation(x0, x1, z0, z1, step=0.8, shape='block', point=+1, rng=None, jitter=0.12, lane=None):
    """Where the soldiers stand: (x, z) points on a grid inside x0..x1, z0..z1.
    shape: 'block' fills the rectangle; 'wedge' is an arrowhead pointing toward +x (point=+1) or -x,
    as armies are drawn on battle maps; 'column' is a rectangle with a lane down its middle (lane=width).
    lane=(za, zb) also leaves an empty lane across z."""
    rng = rng if rng is not None else np.random.default_rng(1)
    xs = np.arange(x0, x1, step); zs = np.arange(z0, z1, step)
    zc = 0.5 * (z0 + z1); half = 0.5 * (z1 - z0); span = max(1e-6, x1 - x0)
    pts = []
    for z in zs:
        if isinstance(lane, tuple) and lane[0] < z < lane[1]: continue
        for x in xs:
            if shape == 'wedge':
                u = (x - x0) / span if point > 0 else (x1 - x) / span    # 0 at the back, 1 at the tip
                if abs(z - zc) > half * (1.0 - 0.85 * u): continue
                if abs(z - zc) < half * 0.35 * (1.0 - u) and u < 0.55: continue   # notch at the back, like an arrow
            if shape == 'column' and isinstance(lane, (int, float)) and abs(z - zc) < lane / 2: continue
            pts.append((x + rng.uniform(-jitter, jitter), z + rng.uniform(-jitter, jitter)))
    return pts

def army(points, coat='vermilion', helmet='ochre', weapon='spear', shield_col=None, face=+1, h=1.6, y=0.0,
         near=None, far_detail_at=25.0, id_base=6, rng=None):
    """A crowd of soldiers on the given (x, z) points, as one vertex array to add to a set.
    Soldiers more than far_detail_at metres from `near` (an (x, z) point, e.g. the camera's usual spot)
    use the cheap low-detail figure. Heights vary a little so the ranks don't read as a pattern."""
    rng = rng if rng is not None else np.random.default_rng(3)
    full = soldier(coat, helmet, weapon, shield_col, 'full', face, h)
    low = soldier(coat, helmet, weapon, shield_col, 'low', face, h)
    out = []
    for k, (x, z) in enumerate(points):
        t = full
        if near is not None and math.hypot(x - near[0], z - near[1]) > far_detail_at: t = low
        a = t.copy()
        sc = 1.0 + rng.uniform(-0.05, 0.05)
        a[:, 0:3] *= sc
        a[:, 0] += x; a[:, 1] += y; a[:, 2] += z
        a[:, 13] = id_base + 8 * (k % 30) + (a[:, 13] - 1)     # neighbours get different ids so ink outlines each one
        out.append(a)
    return np.concatenate(out) if out else np.zeros((0, 14), np.float32)
