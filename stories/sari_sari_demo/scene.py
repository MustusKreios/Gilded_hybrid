"""Hybrid test: a sari-sari store front built in 3D, with two flat Gilded cutout characters as standees.

6 seconds, 1080x1920, 30 fps. One continuous camera move (crane down from the street, push to the
window, arc left past the bars, then down to the coin on the counter). A boy walks in and asks for
candy, the shopkeeper answers, he puts a coin on the counter, the gold leaf on the coin catches the
light and the lights go down to it (the closing beat).

    python stories/sari_sari_demo/scene.py stills out/stills 0 45 90 130 165 179
    python stories/sari_sari_demo/scene.py sheet out/sheet.png
    python stories/sari_sari_demo/scene.py video out/test_silent.mp4
    python stories/sari_sari_demo/scene.py words out/test_words.json
    python -m hybrid.captions out/test_silent.mp4 out/test_words.json out/test.mp4   # gold word captions

The demo has no recorded voice, so its word timings come from the dialogue's mouth timing.
Set HYB_CAPTIONS=scroll to draw the older vellum scroll into the pictures instead.
"""
import os, sys, math, subprocess
import numpy as np
import cairo

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, '..', '..'))
sys.path.insert(0, ROOT)
from hybrid.gl3d import Renderer, Builder, Mat, KIND_GOLD, KIND_EMISSIVE, Card, hexc, translate, rot_x, rot_z, normalize, auto_dof, set_look
from hybrid import props
from hybrid.standee import Standee, painted_card, gcc_core
from gcc import acting, lipsync
from gcc.rig import Look
from gcc.core import draw_scroll, shape, dots, dark, INK, WL, VELLUM, VERM, BOLE, UNC, ROSE, SKIN

W, H, FPS, N = 1080, 1920, 30, 180
SS = int(os.environ.get('HYB_SS', '2'))
gcc_core.set_canvas(W, H, FPS)

def lerp(a, b, t): return a + (b - a) * t
def clamp(x, a=0.0, b=1.0): return max(a, min(b, x))
def eio(t): t = clamp(t); return 0.5 - 0.5 * math.cos(math.pi * t)
def prog(f, a, b): return clamp((f - a) / (b - a))

# ---------------------------------------------------------------- pigments (Gilded Illumination palette; sets v2 adds painted patterns)
P = dict(
    street=Mat('cdbb98', pattern='plaster'), curb=Mat('bfae8c', pattern='blocks'), wall=Mat('8fa6c4', '62789c', pattern='blocks'),
    wains=Mat('c46638', pattern='planks'),
    trim=Mat('efe2c4', 'c9b994'), wood=Mat('b8893a', pattern='planks'), bars=Mat('27398a', '1d2b6b', pattern='metal'),
    awning=Mat('c8673d', pattern='corrugated'), ridge=Mat('c8673d'), roof=Mat('7e2a18', pattern='boards'),
    back=Mat('3d8a77', '276455', pattern='boards'), floor=Mat('a8553a', pattern='tiles'), shelf=Mat('6b4524', pattern='planks'),
    side=Mat('3a8073', '255a50', pattern='boards'), ceiling=Mat('6b4524', '4a2f1a', pattern='planks'),
    glass=Mat('d6e2d4', 'aebfb4'), lid=Mat('c8321f'), coral=Mat('ff5770'), peach=Mat('ffbc84'),
    rose=Mat('d97a8a'), verd=Mat('3f8f7a'), azure=Mat('4f86cf'), lemon=Mat('f3e27a'), magenta=Mat('ed278f'),
    vellum=Mat('efe2c4'), sage=Mat('7d9466', '5a6f4b', pattern='blocks'), straw=Mat('d9b968', pattern='plaster'), olive=Mat('8a8a4a'),
    pot=Mat('b5562e'), lilac=Mat('9c97b3'), ink=Mat('2a1a10', '2a1a10'), lapis=Mat('27398a'),
    door=Mat('6b4524', pattern='planks'), fridge=Mat('efe2c4', 'b9b2a4', pattern='metal'), fridge_band=Mat('c8321f', pattern='label'),
    bulb=Mat('fff1c4', 'fff1c4', KIND_EMISSIVE), gold=Mat('c99a3e', '7a5622', KIND_GOLD),
)

LAMP = (0.55, 2.45, -1.15)
COUNTER_Y = 0.86
COIN_SPOT = (0.22, COUNTER_Y + 0.005, 0.10)
COIN_R = 0.045

def build_set():
    """The sari-sari store, sets v2: the same layout as v1 (window, counter, lamp, coin spot), dressed
    like a real store with painted surfaces, packed shelves, hanging sachets and street clutter."""
    b = Builder()
    rng = np.random.default_rng(4)
    # street and sidewalk
    b.box(-9, -0.1, -10, 9, 0.0, 12, P['street'])
    b.box(-3.2, 0.0, 0.0, 3.2, 0.08, 1.9, P['curb'])
    b.box(-3.2, 0.0, 1.9, 3.2, 0.1, 2.02, Mat('a39573'))                        # curb lip
    # store front wall with the window opening (x -1.6..1.6, y COUNTER_Y..2.35)
    b.box(-2.4, 0, -0.15, -1.72, 3.7, 0, P['wall']); b.box(1.72, 0, -0.15, 2.4, 3.7, 0, P['wall'])
    b.box(-1.72, 2.47, -0.15, 1.72, 3.7, 0, P['wall'])
    b.box(-1.72, 0.18, -0.15, 1.72, COUNTER_Y - 0.06, 0.02, P['wains'])
    b.box(-2.4, 0, 0.0, 2.4, 0.18, 0.04, P['trim'])                              # skirting
    for x0, x1 in ((-1.72, -1.6), (1.6, 1.72)): b.box(x0, COUNTER_Y, -0.15, x1, 2.47, 0.05, P['trim'])
    b.box(-1.72, 2.35, -0.15, 1.72, 2.47, 0.05, P['trim'])
    # counter ledge
    b.box(-1.7, COUNTER_Y - 0.06, -0.45, 1.7, COUNTER_Y, 0.32, P['wood'])
    b.box(-1.7, COUNTER_Y - 0.10, 0.30, 1.7, COUNTER_Y - 0.06, 0.32, P['trim'])
    # window bars, with the serving gap in the middle
    for x in np.arange(-1.45, 1.5, 0.29):
        if -0.5 < x < 0.5: continue
        b.box(x - 0.022, COUNTER_Y + 0.001, 0.04, x + 0.022, 2.349, 0.085, P['bars'])
    b.box(-1.6, 1.62, 0.046, -0.5, 1.66, 0.079, P['bars']); b.box(0.5, 1.62, 0.046, 1.6, 1.66, 0.079, P['bars'])
    # awning: a corrugated sheet on two brackets
    props.corrugated_roof(b, -2.6, 2.6, 2.98, 0.0, 1.25, drop=0.42, colour='c8673d')
    for x in (-2.3, 2.3):
        b.box(x - 0.03, 2.56, 0.0, x + 0.03, 2.62, 1.2, P['ink'])
    # sign board area and roof
    b.box(-2.5, 3.7, -3.2, 2.5, 3.82, 0.12, P['roof'])
    # ---- interior
    b.box(-2.3, -0.01, -3.0, 2.3, 0.0, -0.15, P['floor'])
    b.box(-2.3, 0, -3.1, 2.3, 3.7, -3.0, P['back'])
    b.box(-2.4, 0, -3.0, -2.3, 3.7, -0.15, P['side']); b.box(2.3, 0, -3.0, 2.4, 3.7, -0.15, P['side'])
    b.box(-2.3, 3.0, -3.0, 2.3, 3.05, -0.15, P['ceiling'])
    for z in np.arange(-2.8, -0.2, 0.6):                                        # ceiling joists
        b.box(-2.3, 2.92, z - 0.04, 2.3, 3.0, z + 0.04, P['shelf'])
    # back shelf unit, packed, and a drinks fridge in the right corner
    props.shelf_unit(b, -2.2, 1.45, 0.38, 2.72, -3.0, levels=(0.08, 0.52, 0.96, 1.40, 1.84, 2.28), rng=rng, wood=P['shelf'])
    b.box(1.55, 0.0, -2.95, 2.25, 1.95, -2.3, P['fridge'])
    b.box(1.55, 1.70, -2.31, 2.25, 1.92, -2.28, P['fridge_band'])
    b.box(1.6, 0.1, -2.30, 2.2, 1.64, -2.29, Mat('bcd3ef', '8ea7c4'))           # glass door
    for y in (0.45, 0.85, 1.25):                                                # bottles seen through it
        props.bottles(b, 1.64, y, -2.45, rng, n=8, r=0.033, h=0.3)
        b.box(1.58, y - 0.02, -2.9, 2.22, y, -2.32, P['ink'])
    b.box(2.15, 0.6, -2.29, 2.18, 1.3, -2.25, P['ink'])                          # handle
    # side walls: a narrow shelf of sacks and boxes on the floor, a fan and a clock
    for z in (-2.2, -1.55):
        props.sack(b, -2.0, 0.0, z, rng, colour=['vellum', 'straw'][int(z > -2)])
    for i, (x, z) in enumerate(((1.95, -1.9), (1.95, -1.35), (1.95, -1.9))):
        props.box_goods(b, x - 0.25, 0.0 + 0.36 * (i == 2), z - 0.2, 0.5, 0.36, 0.4, ['straw', 'ochre', 'vellum'][i])
    props.wall_fan(b, -1.9, 2.55, -2.99)
    props.wall_clock(b, 1.0, 2.84, -2.99, r=0.11)
    # hanging sachet strips behind the window and bags of chips deeper in the store
    props.sachet_strips(b, -1.5, 1.5, 2.2, -0.30, rng, n=13, skip=(-0.55, 0.5))
    props.hanging_bags(b, -1.9, -0.7, 2.62, -1.7, rng, n=5)
    props.hanging_bags(b, 1.25, 2.1, 2.62, -1.7, rng, n=3)
    # the big jars on the counter, either side of the serving gap
    for x in (-1.38, -1.06, 1.06, 1.36):
        props.big_jar(b, x, COUNTER_Y, -0.18, rng, r=0.12, h=0.3)
    # the lamp: cord, shade, bulb
    b.box(LAMP[0] - 0.006, LAMP[1] + 0.12, LAMP[2] - 0.006, LAMP[0] + 0.006, 3.0, LAMP[2] + 0.006, P['ink'])
    b.cylinder(LAMP[0], LAMP[1] + 0.05, LAMP[2], 0.17, 0.09, P['verd'], r_top=0.05, segs=20, cap=False)
    b.sphere(LAMP[0], LAMP[1], LAMP[2], 0.06, 0.075, 0.06, P['bulb'])
    # ---- neighbours
    b.box(-8, 0, -4, -2.5, 3.3, 0, P['sage'])
    props.corrugated_roof(b, -8.2, -2.4, 3.3, -4.2, 0.3, drop=0.3, colour='7e2a18')
    b.box(-4.6, 0.9, -0.02, -3.3, 2.3, 0.06, P['azure']); b.box(-4.68, 0.82, -0.03, -3.22, 0.9, 0.08, P['trim'])
    for x in np.arange(-4.5, -3.3, 0.16): b.box(x, 0.9, 0.06, x + 0.03, 2.3, 0.09, P['bars'])
    b.box(-6.6, 0.0, -0.02, -5.5, 2.2, 0.05, P['door'])
    b.box(2.5, 0, -4, 8, 2.9, 0, P['straw'])
    props.corrugated_roof(b, 2.4, 8.2, 2.9, -4.2, 0.3, drop=0.3, colour='3f8f7a')
    b.box(3.4, 0.0, -0.02, 4.3, 2.1, 0.05, P['door'])                          # a door
    b.box(4.9, 1.0, -0.02, 6.2, 2.2, 0.06, P['azure'])
    for x in np.arange(5.0, 6.2, 0.16): b.box(x, 1.0, 0.06, x + 0.03, 2.2, 0.09, P['bars'])
    # street clutter: bench, crates of bottles, plants, a stool, a pole with cables
    b.box(1.55, 0.42, 0.55, 2.35, 0.47, 0.95, P['wood'])
    for x in (1.62, 2.28):
        b.box(x - 0.03, 0.0, 0.6, x + 0.03, 0.42, 0.66, P['wood']); b.box(x - 0.03, 0.0, 0.84, x + 0.03, 0.42, 0.9, P['wood'])
    props.crate(b, -1.45, 0.08, 0.25, colour='vermilion', rng=rng)
    props.crate(b, -1.42, 0.36, 0.27, colour='lemon', rng=rng)
    props.plant_pot(b, -1.95, 0.08, 0.95, rng)
    props.plant_pot(b, 2.7, 0.0, 0.5, rng, scale=1.3, pot='azure')
    props.stool(b, 2.75, 0.08 - 0.08, 1.25, colour='azure')
    props.power_pole(b, 3.1, 2.1)
    for zz, yy, sag in ((2.1, 5.4, 0.5), (2.1, 5.2, 0.35), (2.05, 5.0, 0.6)):
        props.cable(b, (-9, yy, zz), (3.1, yy, zz), sag=sag, n=18)
    props.cable(b, (3.1, 4.9, 2.1), (2.2, 3.4, 0.05), sag=0.15, n=8)            # the store's own wire
    return b.array()

def coin_verts(pos, tilt=0.0):
    b = Builder()
    xf = translate(*pos) @ rot_z(tilt)
    b.cylinder(0, 0, 0, COIN_R, 0.008, P['gold'], segs=28, oid=251, xf=xf)
    return b.array()

# ---------------------------------------------------------------- flat painted pieces
def paint_sky(ctx, w, h):
    bands = ['3a64b8', '4f86cf', '7ea6dc', 'bcd3ef', 'f3d9b4']
    for i, c in enumerate(bands):
        ctx.set_source_rgb(*hexc(c)); ctx.rectangle(0, h * i / len(bands) * 0.85, w, h); ctx.fill()
    rng = np.random.default_rng(11)
    for k in range(6):      # cut-paper clouds
        cx, cy, s = rng.uniform(0.05, 0.95) * w, rng.uniform(0.12, 0.5) * h, rng.uniform(0.7, 1.3)
        def mk(cx=cx, cy=cy, s=s):
            ctx.new_path()
            for dx, dy, r in ((-90, 10, 60), (-20, -25, 80), (60, 0, 70), (120, 20, 50)):
                ctx.arc(cx + dx * s, cy + dy * s, r * s, 0, 2 * math.pi); ctx.close_path()
        # outline only around the whole cloud: a fat ink stroke under, the cream fill over
        ctx.save(); mk(); ctx.set_source_rgb(*INK); ctx.set_line_width(7); ctx.stroke_preserve(); ctx.fill(); ctx.restore()
        ctx.save(); mk(); ctx.set_source_rgb(*hexc('f4ecd6')); ctx.fill(); ctx.restore()
    # far rooftops and coconut palms, lilac-grey
    ctx.set_source_rgb(*hexc('9c97b3'))
    x = 0
    while x < w:
        bw = rng.uniform(120, 260); bh = rng.uniform(80, 200)
        ctx.rectangle(x, h * 0.86 - bh, bw, bh + h); ctx.fill()
        ctx.move_to(x - 10, h * 0.86 - bh); ctx.line_to(x + bw / 2, h * 0.86 - bh - 60); ctx.line_to(x + bw + 10, h * 0.86 - bh); ctx.fill()
        x += bw + rng.uniform(10, 60)
    for px in (0.18, 0.31, 0.74, 0.9):
        X = px * w; base = h * 0.86
        ctx.set_line_width(10); ctx.move_to(X, base); ctx.curve_to(X + 10, base - 150, X + 30, base - 260, X + 20, base - 360); ctx.stroke()
        for a in range(7):
            ang = a / 7 * 2 * math.pi
            ctx.move_to(X + 20, base - 360)
            ctx.curve_to(X + 20 + 60 * math.cos(ang), base - 380 + 30 * math.sin(ang) - 30,
                         X + 20 + 120 * math.cos(ang), base - 340 + 40 * math.sin(ang),
                         X + 20 + 140 * math.cos(ang), base - 320 + 60 * abs(math.sin(ang)))
            ctx.set_line_width(16); ctx.stroke()

def paint_sign(ctx, w, h):
    def board():
        ctx.new_path(); ctx.rectangle(8, 8, w - 16, h - 16)
    shape(ctx, board, VERM, rim=dark(VERM, 0.78), rimw=12, lw=6)
    dots(ctx, [(30 + i * 34, 26) for i in range(int((w - 60) / 34) + 1)], r=4, col=WL)
    dots(ctx, [(30 + i * 34, h - 26) for i in range(int((w - 60) / 34) + 1)], r=4, col=WL)
    ctx.select_font_face(UNC); ctx.set_font_size(h * 0.40)
    t = 'Tindahan ni Aling Nena'
    e = ctx.text_extents(t)
    ctx.move_to(w / 2 - e.width / 2 - e.x_bearing, h * 0.64)
    ctx.text_path(t); ctx.set_source_rgb(*VELLUM); ctx.fill_preserve(); ctx.set_source_rgb(*INK); ctx.set_line_width(2.5); ctx.stroke()

SKY = painted_card(2400, 1400, paint_sky)
SIGN = painted_card(1600, 230, paint_sign)

# ---------------------------------------------------------------- cast
BOY = Standee(Look(tunic=hexc('4f86cf'), tunic_shade=hexc('3a64a8'), leg=hexc('2f3f6b'), leg_far=hexc('24305a'),
                   scarf=None, belt=None, hair=hexc('2a1a10'), hair_style='short', boot=hexc('6b3a1e')), 1.22)
NENA = Standee(Look(tunic=hexc('d97a8a'), tunic_shade=hexc('b05868'), garment='robe', hair_style='long',
                    hair=hexc('2a1a10'), belt=None, scarf=None, cheek=hexc('c8573f')), 1.56)

LINES = [(46, 107, 'Aling Nena, pabili po ng kendi!'), (107, 146, 'Piso lang, anak.')]
TALK = lipsync.Dialogue({
    'boy': [lipsync.MouthTrack.from_text(LINES[0][2], LINES[0][0] + 2, LINES[0][1] - 12)],
    'nena': [lipsync.MouthTrack.from_text(LINES[1][2], LINES[1][0] + 2, LINES[1][1] - 6)],
})

BOY_FROM, BOY_TO = np.array([2.0, 0.0, 1.45]), np.array([0.5, 0.0, 0.62])
WALK_END = 52

def boy_state(f):
    if f < WALK_END:
        k = f / WALK_END
        pos = BOY_FROM + (BOY_TO - BOY_FROM) * (k * (2 - k) * 0.35 + 0.65 * k)   # slows into the stop
        pose, dy = acting.walk(f, speed=1.15, stride=0.6)
        base = acting.act(f, 'happy', 'rest', talk=TALK.at('boy', f), seed=3)
        base.update(pose)
        return pos, base, dy
    reach = eio(prog(f, 134, 146)) * (1 - eio(prog(f, 158, 170)))
    emo = 'happy' if f < 104 else ('neutral' if f < 132 else 'proud')
    pose = acting.perform(f, 'speak' if f < 104 else 'listen', emo, speech=TALK.at('boy', f), seed=3)
    if reach > 0:
        pose['armN'] = (lerp(pose['armN'][0], -0.35, reach), lerp(pose['armN'][1], -0.05, reach))
        pose['lean'] += 0.06 * reach
    pose['legs'] = 0.06
    return BOY_TO, pose, 0.0

def nena_state(f):
    emo = 'neutral' if f < 60 else ('happy' if f < 150 else 'loving')
    intent = 'listen' if f < 106 else ('speak' if f < 146 else 'idle')
    pose = acting.perform(f, intent, emo, speech=TALK.at('nena', f), seed=8, attention=(2, 1))
    return np.array([-0.28, 0.0, -0.6]), pose

# ---------------------------------------------------------------- camera: one continuous move
CAM_KEYS = [   # frame, eye, target, fov
    (0,   (2.6, 1.95, 8.6), (0.25, 1.95, 0.0), 44),
    (55,  (1.8, 1.75, 6.2), (0.2, 1.4, -0.1), 42),
    (105, (0.9, 1.5, 4.5), (0.15, 1.25, -0.1), 40),
    (138, (0.8, 1.32, 3.0), (0.25, 1.05, 0.0), 38),
    (164, (0.18, 1.06, 1.15), (0.22, 0.90, 0.09), 36),
    (180, (0.2, 1.0, 0.74), (0.22, 0.885, 0.10), 35),
]

def catmull(p0, p1, p2, p3, t):
    t2, t3 = t * t, t * t * t
    return 0.5 * ((2 * p1) + (-p0 + p2) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t2 + (-p0 + 3 * p1 - 3 * p2 + p3) * t3)

def camera(f):
    ks = CAM_KEYS
    i = max(j for j in range(len(ks) - 1) if ks[j][0] <= f) if f < ks[-1][0] else len(ks) - 2
    a, b = ks[i], ks[i + 1]
    t = clamp((f - a[0]) / (b[0] - a[0]))
    pick = lambda j: ks[max(0, min(len(ks) - 1, j))]
    vals = []
    for k in (1, 2, 3):
        p = [np.asarray(pick(j)[k], np.float64) for j in (i - 1, i, i + 1, i + 2)]
        vals.append(catmull(*p, t))
    return dict(eye=vals[0], target=vals[1], fov=float(vals[2]), near=0.05, far=60.0)

def eased_frame(f):
    """A gentle ease in at the start and a slow settle at the end of the move."""
    x = f / (N - 1)
    y = x + 0.06 * math.sin(math.pi * x) * (1 - x) - 0.04 * math.sin(math.pi * x) * x
    return clamp(y) * (N - 1)

# ---------------------------------------------------------------- frame
R = None

def renderer():
    global R
    if R is None:
        R = Renderer(W, H, ss=SS)
        R.load_set(build_set())
    return R

def frame(f):
    r = renderer()
    cam = camera(eased_frame(f))
    eye = cam['eye']
    cards = [Card(SKY, np.array([-16.0, -1.0, -22.0]), np.array([1.0, 0, 0]), np.array([0, 1.0, 0]), (32.0, 18.6), unlit=True, card_id=254),
             Card(SIGN, np.array([-1.75, 2.97 + 0.08, 0.13]), np.array([1.0, 0, 0]), np.array([0, 1.0, 0]), (3.5, 0.5), card_id=200, casts=False)]
    bpos, bpose, bdy = boy_state(f)
    bcard, bpts = BOY.card(f, bpose, bpos, eye, face=-1, dy_px=bdy)
    npos, npose = nena_state(f)
    ncard, _ = NENA.card(f, npose, npos, eye, face=1)
    cards += [ncard, bcard]
    # the coin: in his hand, then laid on the counter
    hand = bpts.get('hand', bpos + np.array([0, 0.7, 0]))
    k = eio(prog(f, 146, 156))
    arc = math.sin(math.pi * k) * 0.06
    cpos = np.asarray(hand) * (1 - k) + np.asarray(COIN_SPOT) * k + np.array([0, arc, 0])
    if k < 1: cpos = cpos + np.array([0, 0, 0.02])
    r.set_dynamic(coin_verts(cpos, tilt=(1 - k) * 1.2))
    dim = 1.0 - 0.5 * eio(prog(f, 158, 174))
    glow = 0.5 * eio(prog(f, 160, 170)) * (1 - 0.45 * eio(prog(f, 170, 179)))
    look = dict(lampPos=LAMP, lampK=1.0, lampBoxA0=(-2.35, -0.1, -3.05), lampBoxA1=(2.35, 3.1, -0.14),
                lampBoxB0=(-1.62, COUNTER_Y - 0.07, -0.16), lampBoxB1=(1.62, 2.36, 0.34), lampCol=(1.0, 0.66, 0.30), dimK=dim,
                glintX=lerp(-0.4, 0.9, prog(f, 152, 178)), goldLit=lerp(0.15, 1.0, eio(prog(f, 148, 158))),
                coinC=tuple(COIN_SPOT), coinR=COIN_R, glowWorld=np.asarray(COIN_SPOT) + np.array([0, 0.01, 0]),
                glowK=glow, glowR=0.06, lineW=2.6, wlK=0.30)
    # sets v2: lens blur from the camera distance, a dark haze deep inside the store
    look.update(set_look(), dof=auto_dof(cam['eye'], cam['target']), hazeCol=hexc('2b2540'), hazeK=0.45,
                hazeStart=max(2.0, float(np.linalg.norm(np.asarray(cam['eye']) - np.asarray(cam['target'])))), hazeLen=5.0)
    # the shadow map tightens around the counter for the close-up, so shadow edges stay crisp up close
    tk = eio(prog(f, 140, 162))
    light = dict(dir=(0.55, 0.78, 0.58), center=tuple(np.array([0.0, 1.0, -0.5]) * (1 - tk) + np.array([0.2, 0.9, 0.0]) * tk),
                 box=lerp(6.5, 1.6, tk))
    img, _ = r.render(cam, cards, light, look)
    return captions(img, f)

CAPTIONS = os.environ.get('HYB_CAPTIONS', 'words')   # 'words': gold word captions burned after (hybrid.captions); 'scroll': old vellum scroll

def words_json():
    """Word timings for hybrid.captions, from the dialogue's mouth timing (this demo has no recorded voice)."""
    segs = []
    for (a, b, text), end_pad in zip(LINES, (12, 6)):
        t0, t1 = (a + 2) / FPS, (b - end_pad) / FPS
        ws = text.split(); tot = sum(len(w) + 1 for w in ws); t = t0; out = []
        for w in ws:
            d = (t1 - t0) * (len(w) + 1) / tot
            out.append(dict(w=w, s=round(t, 3), e=round(t + d * 0.92, 3))); t += d
        segs.append(dict(text=text, words=out))
    return dict(segments=segs)

def captions(img, f):
    if CAPTIONS != 'scroll': return img
    h, w = img.shape[:2]
    surf = cairo.ImageSurface(cairo.FORMAT_RGB24, w, h)
    buf = np.frombuffer(surf.get_data(), np.uint8).reshape(h, surf.get_stride() // 4, 4)
    buf[:, :w, 0] = img[..., 2]; buf[:, :w, 1] = img[..., 1]; buf[:, :w, 2] = img[..., 0]
    surf.mark_dirty()
    ctx = cairo.Context(surf); ctx.set_line_join(cairo.LINE_JOIN_ROUND)
    draw_scroll(ctx, f, LINES, span=(LINES[0][0] - 4, LINES[-1][1] + 1), w=940, size=50)
    surf.flush()
    out = np.frombuffer(surf.get_data(), np.uint8).reshape(h, surf.get_stride() // 4, 4)[:, :w, [2, 1, 0]]
    return np.ascontiguousarray(out)

# ---------------------------------------------------------------- command line
def main(argv):
    from PIL import Image, ImageDraw
    cmd = argv[1] if len(argv) > 1 else 'sheet'
    if cmd == 'stills':
        out = argv[2]; os.makedirs(out, exist_ok=True)
        for f in map(int, argv[3:]):
            Image.fromarray(frame(f)).save(os.path.join(out, f'f{f:04d}.png')); print('still', f, flush=True)
    elif cmd == 'sheet':
        out = argv[2]; frames = list(map(int, argv[3:])) or [0, 30, 60, 90, 120, 140, 155, 168, 179]
        tw = 360; th = int(tw * H / W); cols = 3; rows = (len(frames) + cols - 1) // cols
        sheet = Image.new('RGB', (cols * tw, rows * th), (12, 18, 53)); d = ImageDraw.Draw(sheet)
        for i, f in enumerate(frames):
            im = Image.fromarray(frame(f)).resize((tw, th), Image.LANCZOS)
            x, y = (i % cols) * tw, (i // cols) * th; sheet.paste(im, (x, y))
            t = f'f{f} {f / FPS:.2f}s'; d.rectangle([x + 4, y + 4, x + 10 + 7 * len(t), y + 20], fill=(20, 14, 8)); d.text((x + 7, y + 6), t, fill=(244, 236, 214))
            print('sheet frame', f, flush=True)
        sheet.save(out); print('sheet', out)
    elif cmd == 'words':
        import json
        json.dump(words_json(), open(argv[2], 'w', encoding='utf-8'), ensure_ascii=False, indent=1); print('words', argv[2])
    elif cmd == 'video':
        out = argv[2]
        p = subprocess.Popen(['ffmpeg', '-y', '-loglevel', 'error', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}',
                              '-r', str(FPS), '-i', '-', '-c:v', 'libx264', '-preset', 'slow', '-crf', '17', '-pix_fmt', 'yuv420p',
                              '-movflags', '+faststart', out], stdin=subprocess.PIPE)
        for f in range(N):
            p.stdin.write(frame(f).tobytes())
            if f % 20 == 0: print('frame', f, flush=True)
        p.stdin.close(); p.wait(); print('video', out)

if __name__ == '__main__':
    main(sys.argv)
