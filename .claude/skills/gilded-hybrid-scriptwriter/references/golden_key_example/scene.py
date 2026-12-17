"""The Golden Key: a 43-second Gilded Hybrid short written by the gilded-hybrid-scriptwriter skill.

Shots, cuts, punch-ins, glints and glow pulses come from plan_frames.json (shot_plan.py), faces from the emojis
in lines.json, mouths and timing from the Kokoro voice. Two sets: the bakery (the sari-sari front, restocked
with bread) and a small harbor pier. Loop ending: the last shot ends on the first shot's camera and state.

    python stories/golden_key/scene.py sheet out/golden_key_sheet.png
    python stories/golden_key/scene.py video out/golden_key_silent.mp4
"""
import os, sys, math, json, subprocess, importlib.util
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, '..', '..'))
sys.path.insert(0, ROOT)
_spec = importlib.util.spec_from_file_location('demo', os.path.join(ROOT, 'stories', 'sari_sari_demo', 'scene.py'))
demo = importlib.util.module_from_spec(_spec); _spec.loader.exec_module(demo)

from hybrid.gl3d import Renderer, Builder, Mat, Card, hexc, translate, rot_x, rot_y, rot_z
from hybrid.standee import Standee, painted_card
from gcc import acting, lipsync
from gcc.rig import Look
from gcc.emoji import emoji_tracks
from gcc.core import shape, dots, dark, INK, WL, VELLUM, VERM, UNC

W, H, FPS = 1080, 1920, 30
SS = int(os.environ.get('HYB_SS', '2'))
lerp, clamp, eio, prog = demo.lerp, demo.clamp, demo.eio, demo.prog
P, LAMP, CY = demo.P, demo.LAMP, demo.COUNTER_Y

VOICE = json.load(open(os.path.join(HERE, 'voice.json'), encoding='utf-8'))
PLAN = json.load(open(os.path.join(HERE, 'plan_frames.json'), encoding='utf-8'))
N = PLAN['frames']
FR = lambda t: int(round(t * FPS))
L = [(FR(l['start']), FR(l['end'])) for l in VOICE['lines']]
SH = [s['start'] for s in PLAN['shots']]                       # shot start frames
EV = lambda do: [e['frame'] for e in PLAN['events'] if e['do'] == do]
GLINTS, GLOWS, PUNCHES = EV('glint'), EV('glow'), EV('punch')

_samples, _sr = lipsync.load_audio(os.path.join(HERE, 'voice.wav'), 16000)
def _track(i):
    a, b = VOICE['lines'][i]['start'], VOICE['lines'][i]['end']
    return lipsync.MouthTrack.from_samples(_samples[int(a * _sr):int(b * _sr)], _sr, FPS, start_frame=FR(a))
TALK = lipsync.Dialogue({'buddy': [_track(i) for i, l in enumerate(VOICE['lines']) if l['who'] == 'buddy']})
FACES = emoji_tracks(os.path.join(HERE, 'lines.json'), os.path.join(HERE, 'words.json'), FPS,
                     start={'mateo': 'surprised', 'buddy': 'happy'})

# ---------------------------------------------------------------- cast
MATEO = Standee(Look(tunic=hexc('efe2c4'), tunic_shade=hexc('c9b994'), scarf=hexc('b5562e'), belt=None,
                     hair=hexc('2a1a10'), hair_style='short', leg=hexc('6b4a2e'), leg_far=hexc('523822')), 1.66)
BUDDY = Standee(Look(tunic=hexc('3f8f7a'), tunic_shade=hexc('2f6e5d'), scarf=None, hair=hexc('3a2418'),
                     hair_style='short', beard=True, leg=hexc('2f3f6b'), leg_far=hexc('24305a')), 1.68)
TOURIST = Standee(Look(tunic=hexc('4f86cf'), tunic_shade=hexc('3a64a8'), scarf=hexc('f3e27a'), belt=None,
                       hair=hexc('c98a3e'), hair_style='long'), 1.62)
DEALER = Standee(Look(tunic=hexc('9c97b3'), tunic_shade=hexc('7b7694'), garment='robe', hair=hexc('d8d0c0'),
                      hair_style='short', beard=True, scarf=None, belt=hexc('2a1a10')), 1.6)
COLL = [Standee(Look(tunic=hexc(c), tunic_shade=dark(hexc(c), 0.8), hair=hexc(h), hair_style=s, scarf=None), 1.6)
        for c, h, s in (('ed278f', '2a1a10', 'long'), ('f3e27a', '6b3a1e', 'short'), ('ff5770', '2a1a10', 'hood'))]
VELVET = Standee(Look(tunic=hexc('5b2a6e'), tunic_shade=hexc('431f52'), garment='robe', hair=hexc('1a1010'),
                      hair_style='short', scarf=hexc('c99a3e'), belt=None), 1.72)

MATEO_AT = np.array([-0.15, 0.0, -0.55])
WIN_AT = np.array([0.45, 0.0, 0.62])                  # the customer spot at the window
BUDDY_AT = np.array([-1.2, 0.0, 0.95])                # on the sidewalk, behind the flour sacks
PIER_AT = np.array([0.1, 0.5, 0.0])
KEY_COUNTER = np.array([0.18, CY + 0.004, 0.12])
HOOK = np.array([0.34, 2.06, -0.28])

# ---------------------------------------------------------------- sets
def build_bakery():
    b = Builder()
    verts = [demo.build_set()]
    # bread on the counter edge and in a basket, flour sacks on the sidewalk, the key hook
    for i, x in enumerate((-1.45, -1.2, -0.95)):
        b.sphere(x, CY + 0.06, 0.05, 0.11, 0.07, 0.08, P['straw'] if i % 2 else P['peach'], segs=14, rings=8)
    b.cylinder(1.05, CY, 0.05, 0.2, 0.09, P['wood'], r_top=0.24, segs=20)
    for dx in (-0.08, 0.06, 0.0):
        b.sphere(1.05 + dx, CY + 0.12, 0.05 + 0.04 * (dx > 0), 0.08, 0.06, 0.07, P['peach'], segs=12, rings=8)
    for x, z, s in ((-1.35, 1.28, 1.0), (-0.98, 1.3, 0.9), (-1.62, 1.22, 0.95), (-1.18, 1.32, 0.8)):
        b.sphere(x, 0.3 * s, z, 0.24 * s, 0.32 * s, 0.2 * s, P['vellum'], segs=16, rings=10)
    b.sphere(-1.2, 0.72, 1.3, 0.2, 0.18, 0.17, P['vellum'], segs=16, rings=10)
    b.box(HOOK[0] - 0.05, HOOK[1] + 0.03, HOOK[2] - 0.02, HOOK[0] + 0.05, HOOK[1] + 0.06, HOOK[2] + 0.02, P['ink'])
    b.box(HOOK[0] - 0.006, HOOK[1] - 0.005, HOOK[2] - 0.006, HOOK[0] + 0.006, HOOK[1] + 0.03, HOOK[2] + 0.006, P['ink'])
    # swap the candy shelves' look: loaves along the back shelves
    for sy in (0.95, 1.5, 2.05):
        for x in np.arange(-1.7, 1.75, 0.3):
            b.sphere(x, sy + 0.07, -2.5, 0.12, 0.07, 0.08, P['straw' if int(x * 10) % 2 else 'peach'], segs=12, rings=6)
    verts.append(b.array())
    return np.concatenate(verts)

def build_harbor():
    b = Builder()
    sea = Mat('4f86cf', '3a64a8'); deep = Mat('27398a', '1d2b6b')
    b.box(-30, -0.4, -30, 30, 0.0, 30, sea)
    for i in range(14):                                 # cut-paper wave strips
        z = -6 + i * 0.9
        b.box(-12, 0.0, z, 12, 0.012, z + 0.12, deep)
    b.box(-1.2, 0.44, -6.0, 1.0, 0.5, 1.2, P['wood'])                       # pier deck
    for z in np.arange(-5.6, 1.2, 0.5): b.box(-1.2, 0.5, z, 1.0, 0.505, z + 0.02, P['shelf'])
    for x in (-1.15, 0.95):
        for z in (-5.5, -3.5, -1.5, 0.9):
            b.cylinder(x, -0.4, z, 0.09, 1.0, P['shelf'], segs=14)
    b.box(-1.2, 0.5, 0.86, 1.0, 1.25, 0.92, P['wood'])                     # rail in front (hides the feet)
    b.box(-1.2, 1.25, 0.84, 1.0, 1.31, 0.94, P['trim'])
    for x in (-1.15, -0.4, 0.35, 0.95): b.box(x - 0.04, 0.5, 0.84, x + 0.04, 1.31, 0.94, P['shelf'])
    b.box(-0.9, 0.5, -0.6, -0.5, 0.78, -0.25, P['coral'])                   # bait box
    b.cylinder(-0.6, 0.5, -1.4, 0.18, 0.55, P['azure'], segs=16)           # barrel
    b.box(-8, 0.0, -14, 8, 1.4, -12, P['sage']); b.box(-6, 1.4, -14, -1, 2.6, -12.5, P['straw'])
    b.box(2, 1.4, -14, 6, 2.2, -12.5, P['back'])
    return b.array()

def key_verts(pos, ang=0.0, roll=0.0):
    """The gold key, hanging bow-up from pos (the bow's top), turned by ang about y and roll about z."""
    b = Builder(); g = P['gold']; K = 1.45
    xf = translate(*pos) @ rot_y(ang) @ rot_z(roll)
    b.cylinder(0, 0, 0, 0.032 * K, 0.012, g, segs=24, oid=251, xf=xf @ translate(0, -0.035 * K, 0) @ rot_x(math.pi / 2) @ translate(0, -0.006, 0))
    b.box(-0.008 * K, -0.17 * K, -0.006, 0.008 * K, -0.065 * K, 0.006, g, xf=xf)
    b.box(0.008 * K, -0.17 * K, -0.006, 0.04 * K, -0.152 * K, 0.006, g, xf=xf)
    b.box(0.008 * K, -0.135 * K, -0.006, 0.03 * K, -0.12 * K, 0.006, g, xf=xf)
    return b.array(), np.asarray(pos) + np.array([0, -0.035 * K, 0])

PAINT_SIGN = lambda ctx, w, h: _sign(ctx, w, h, 'Fresh Bread Bakery')
def _sign(ctx, w, h, t):
    def board(): ctx.new_path(); ctx.rectangle(8, 8, w - 16, h - 16)
    shape(ctx, board, VERM, rim=dark(VERM, 0.78), rimw=12, lw=6)
    dots(ctx, [(30 + i * 34, 26) for i in range(int((w - 60) / 34) + 1)], r=4, col=WL)
    dots(ctx, [(30 + i * 34, h - 26) for i in range(int((w - 60) / 34) + 1)], r=4, col=WL)
    ctx.select_font_face(UNC); ctx.set_font_size(h * 0.42)
    e = ctx.text_extents(t); ctx.move_to(w / 2 - e.width / 2 - e.x_bearing, h * 0.64)
    ctx.text_path(t); ctx.set_source_rgb(*VELLUM); ctx.fill_preserve(); ctx.set_source_rgb(*INK); ctx.set_line_width(2.5); ctx.stroke()
SIGN = painted_card(1600, 230, PAINT_SIGN)

R = {}
def renderer(name):
    if 'gl' not in R: R['gl'] = Renderer(W, H, ss=SS)
    r = R['gl']
    if R.get('set') != name:
        r.load_set(build_bakery() if name == 'bakery' else build_harbor()); R['set'] = name
    return r

# ---------------------------------------------------------------- shots: (set, start key, end key) with eye, target, fov
O = ((-0.02, 1.55, 1.85), (-0.12, 1.5, -0.45), 40)       # frame 0 and the loop's last frame
SHOTS = [
    ('bakery', O, ((-0.05, 1.55, 1.6), (-0.13, 1.52, -0.45), 38)),                                          # 1 hook
    ('bakery', ((0.05, 1.5, 0.75), (-0.14, 1.42, -0.55), 37), ((-0.02, 1.5, 0.6), (-0.14, 1.43, -0.55), 35)),   # 2 Mateo close, key up
    ('bakery', ((-0.75, 1.3, 3.05), (-1.2, 1.2, 0.95), 40), ((-0.9, 1.3, 2.75), (-1.2, 1.22, 0.95), 39)),   # 3 buddy
    ('bakery', ((0.95, 1.45, 3.1), (0.25, 1.4, 0.0), 40), ((0.85, 1.45, 2.85), (0.27, 1.42, 0.0), 39)),     # 4 dealer, hook behind
    ('bakery', ((0.95, 1.5, 3.9), (0.35, 1.35, 0.2), 42), ((0.7, 1.5, 3.6), (0.3, 1.38, 0.2), 41)),     # 5 collectors
    ('bakery', ((0.35, 1.6, 2.1), (0.1, 1.6, -0.4), 40), ((0.3, 1.65, 1.85), (0.12, 1.7, -0.35), 38)),   # 6 hang it back
    ('bakery', ((-0.85, 1.25, 2.6), (-1.2, 1.25, 0.95), 39), ((-0.95, 1.2, 2.45), (-1.2, 1.25, 0.95), 38)),   # 7 buddy again
    ('bakery', ((1.0, 1.5, 3.2), (0.3, 1.45, 0.2), 40), ((0.85, 1.5, 2.95), (0.3, 1.45, 0.2), 39)),      # 8 velvet suit
    ('bakery', ((0.42, 1.95, 0.55), (0.34, 1.92, -0.28), 36), ((0.36, 1.92, 0.42), (0.34, 1.9, -0.28), 34)),    # 9 key on hook
    ('bakery', ((0.3, 2.0, 2.1), (-0.05, 1.62, -0.4), 40), ((0.25, 1.62, 1.9), (-0.05, 1.5, -0.4), 39)),    # 10 Mateo looks up
    ('bakery', ((0.37, 1.91, 0.3), (0.34, 1.99, -0.28), 30), ((0.35, 1.97, 0.22), (0.34, 2.0, -0.28), 28)),  # 11 the stamp
    ('harbor', ((0.55, 1.95, 3.4), (0.5, 1.3, 0.2), 42), ((0.45, 1.9, 3.1), (0.5, 1.28, 0.2), 41)),    # 12 pier, fishing
    ('harbor', ((1.55, 0.75, 1.6), (1.32, 0.5, 0.25), 36), ((1.5, 0.7, 1.4), (1.32, 0.45, 0.25), 34)),   # 13 key over water
    ('harbor', ((1.75, 1.85, 3.3), (0.6, 1.0, 0.3), 42), ((1.6, 1.8, 3.05), (0.6, 1.0, 0.3), 41)),      # 14 magnet
    ('bakery', ((0.45, 1.5, 3.2), (0.1, 1.42, -0.3), 42), O),                                            # 15 back to frame 0
]
assert len(SHOTS) == len(SH), (len(SHOTS), len(SH))

def shot_of(f): return max(i for i, s in enumerate(SH) if s <= f)

def camera(f):
    i = shot_of(f); a = SH[i]; b = SH[i + 1] if i + 1 < len(SH) else N - 1
    u = clamp((f - a) / max(1, b - a)); u = lerp(u, eio(u), 0.6)
    if i == len(SH) - 1: u = eio(clamp((f - a) / max(1, N - 1 - a)))    # land exactly on frame 0's key
    _, (e0, t0, v0), (e1, t1, v1) = SHOTS[i]
    mix = lambda x, y: np.asarray(x, float) * (1 - u) + np.asarray(y, float) * u
    fov = lerp(v0, v1, u)
    for p in PUNCHES:
        if a <= p < b: fov -= 5.0 * eio(prog(f, p, p + 8))
    return mix(e0, e1), mix(t0, t1), fov, i

# ---------------------------------------------------------------- acting
def face(who, f): return FACES[who] if who in FACES else 'neutral'

def mateo_pose(f, i):
    g = 'rest'
    if i in (0, 1, 4) or (i == 14 and f >= N - 16): g = 'raise'                    # the key held up
    if i == 5: g = 'reach' if f < SH[5] + 40 else 'rest'
    if i == 9: g = 'think'
    if i == 14 and f < N - 16: g = 'reach' if f > N - 40 else 'rest'
    att = (1, -3) if i in (0, 1, 4, 9) or (i == 14 and f >= N - 16) else (2, 1)
    return acting.perform(f, 'listen', FACES['mateo'], seed=8, gesture=g, attention=att)

def buddy_pose(f, i):
    sp = TALK.at('buddy', f)
    intent = 'speak' if sp and sp.get('mouth', 0) > 0 else 'idle'
    g = {11: 'hold_out', 12: 'hold_out', 13: 'reach'}.get(i, 'point' if intent == 'speak' else 'rest')
    emo = FACES['buddy'] if i < 10 else ('happy' if i < 13 else 'deadpan')
    p = acting.perform(f, intent, emo, speech=sp, seed=5, gesture=g, attention=(1, 1))
    for t0 in L[2][0], L[6][0]:
        if t0 <= f < t0 + 60: p.update(acting.laugh(f, t0, dur=1.4))
    return p

def visitor(f, i):
    """Who stands at the window in shot i: (standee, pose, position offset, slide-in amount)."""
    if i in (0, 14):
        k = eio(prog(f, SH[14] + 6, SH[14] + 30)) if i == 14 else 1.0
        g = 'reach'
        g = 'hold_out' if i == 0 or f >= N - 16 else 'reach'
        p = acting.perform(f, 'listen', 'happy', seed=3, gesture=g, attention=(-2, 2))
        return [(TOURIST, p, WIN_AT + np.array([0.5 + 1.2 * (1 - k), 0, 0.1]))]
    if i == 3:
        p = acting.perform(f, 'awe', 'nervous', seed=11, gesture='point', attention=(-1, -3))
        return [(DEALER, p, WIN_AT)]
    if i == 4:
        out = []
        for j, (st, dx) in enumerate(zip(COLL, (-0.35, 0.35, 0.95))):
            p = acting.perform(f, 'react', 'joy', seed=20 + j, gesture='both_up' if j != 1 else 'raise', attention=(-1, -1))
            out.append((st, p, WIN_AT + np.array([dx, 0, 0.15 * j])))
        return out
    if i == 7:
        p = acting.perform(f, 'present', 'awe', seed=13, gesture='hold_out', attention=(-1, -2))
        return [(VELVET, p, WIN_AT + np.array([0.05, 0, 0]))]
    return []

# ---------------------------------------------------------------- props
def props_bakery(f, i, mpts, vis_pts):
    b = []
    if i == 0 or (i == 14 and f >= N - 16):
        h = np.asarray(mpts['hand']); dyn, c = key_verts(h + np.array([0, 0.09, 0.03])); b.append(dyn)
    elif i == 14:                                       # the tourist hands a key over: the story starts again
        h = np.asarray(vis_pts[0]['hand']) + np.array([0, 0.09, 0.03]); m = np.asarray(mpts['hand']) + np.array([0, 0.09, 0.03])
        k = eio(prog(f, N - 40, N - 16)); dyn, c = key_verts(h * (1 - k) + m * k); b.append(dyn)
    elif i in (1, 2, 4):
        h = np.asarray(mpts['hand']); dyn, c = key_verts(h + np.array([0, 0.09, 0.03])); b.append(dyn)
    elif i == 5:
        h = np.asarray(mpts['hand']) + np.array([0, 0.09, 0.03]); k = eio(prog(f, SH[5] + 8, SH[5] + 36))
        dyn, c = key_verts(h * (1 - k) + HOOK * k, 0.15 * math.sin(f * 0.25) * k); b.append(dyn)
    else:
        sw = 0.1 * math.sin(f * 0.12) * (1 - eio(prog(f, SH[i], SH[i] + 40))) if i == 5 else 0.04 * math.sin(f * 0.07)
        dyn, c = key_verts(HOOK, 0.3 * sw, sw); b.append(dyn)
    bread = None
    if i == 0:                                          # the tourist holds the bread roll
        h = np.asarray(vis_pts[0]['hand']); bread = h + np.array([0, 0.03, 0.04])
    if i == 14 and f >= N - 16:
        h = np.asarray(vis_pts[0]['hand']); bread = h + np.array([0, 0.03, 0.04])
    if bread is not None:
        bb = Builder(); bb.sphere(*bread, 0.07, 0.05, 0.055, P['peach'], segs=14, rings=8); b.append(bb.array())
    if i == 4:                                          # bills in the collectors' hands
        bb = Builder()
        for pt in vis_pts:
            h = np.asarray(pt['hand']); bb.box(h[0] - 0.07, h[1] - 0.01, h[2] + 0.02, h[0] + 0.07, h[1] + 0.06, h[2] + 0.025, P['verd'])
        b.append(bb.array())
    return np.concatenate(b), c

def props_harbor(f, i, bpts):
    b = Builder(); h = np.asarray(bpts['hand'])
    tip = np.array([1.45, 1.55, 0.3])
    def rod(a, z):
        d = z - a; n = np.linalg.norm(d); m = 24
        for k in range(m):
            p = a + d * (k + 0.5) / m; b.box(p[0] - 0.016, p[1] - 0.016, p[2] - 0.016, p[0] + 0.016, p[1] + 0.016, p[2] + 0.016, P['wood'])
    if i in (11, 12):
        rod(h, tip)
        sway = 0.03 * math.sin(f * 0.09)
        end = np.array([1.38 + sway, 0.62, 0.3])
        for k in range(30):                              # fishing line
            p = tip + (end - tip) * (k + 0.5) / 30; b.box(p[0] - 0.005, p[1] - 0.02, p[2] - 0.005, p[0] + 0.005, p[1] + 0.02, p[2] + 0.005, P['ink'])
        dyn, c = key_verts(end, 0.4 * math.sin(f * 0.05), sway * 2)
        return np.concatenate([b.array(), dyn]), c
    # the magnet on a rope, dragged through the water
    drag = 0.25 * math.sin(f * 0.05)
    mag = np.array([1.45 + drag * 0.2, 0.12, 0.55 + drag])
    for k in range(24):
        p = h + (mag + np.array([0, 0.3, 0]) - h) * (k + 0.5) / 24
        b.box(p[0] - 0.014, p[1] - 0.014, p[2] - 0.014, p[0] + 0.014, p[1] + 0.014, p[2] + 0.014, P['straw'])
    red = Mat('c8321f', '8a2216'); tipm = Mat('efe2c4')
    x, y, z = mag; k = 1.9
    b.box(x - 0.09 * k, y + 0.1 * k, z - 0.03 * k, x + 0.09 * k, y + 0.16 * k, z + 0.03 * k, red)
    for s in (-1, 1):
        b.box(x + s * 0.09 * k - 0.03 * k, y - 0.04 * k, z - 0.03 * k, x + s * 0.09 * k + 0.03 * k, y + 0.1 * k, z + 0.03 * k, red)
        b.box(x + s * 0.09 * k - 0.03 * k, y - 0.09 * k, z - 0.03 * k, x + s * 0.09 * k + 0.03 * k, y - 0.04 * k, z + 0.03 * k, tipm)
    return b.array(), None

# ---------------------------------------------------------------- one frame
def gold_look(f, c):
    gx, lit = -5.0, 0.45
    if c is not None:
        c0 = c[0] * 0.8 + c[2] * 0.6
        sweeps = [(0, 24)] + [(g - 2, 22) for g in GLINTS]
        for s, d in sweeps:
            if s <= f < s + d: gx = c0 - 0.3 + 0.6 * (f - s) / d
        lit = 0.45 + 0.55 * max([eio(prog(f, s - 3, s + 3)) * (1 - eio(prog(f, s + d, s + d + 8))) for s, d in sweeps] + [0.0])
    glow = sum(0.35 * eio(prog(f, g, g + 5)) * (1 - eio(prog(f, g + 10, g + 26))) for g in GLOWS)
    return gx, lit, glow

def frame(f):
    eye, target, fov, i = camera(f)
    setname = SHOTS[i][0]; r = renderer(setname)
    cards = [Card(demo.SKY, np.array([-16.0, -1.0, -22.0]), np.array([1.0, 0, 0]), np.array([0, 1.0, 0]), (32.0, 18.6), unlit=True, card_id=254)]
    if setname == 'bakery':
        cards.append(Card(SIGN, np.array([-1.75, 3.05, 0.13]), np.array([1.0, 0, 0]), np.array([0, 1.0, 0]), (3.5, 0.5), card_id=200, casts=False))
        mcard, mpts = MATEO.card(f, mateo_pose(f, i), MATEO_AT, eye, face=1)
        bcard, _ = BUDDY.card(f, buddy_pose(f, i), BUDDY_AT, eye, face=1)
        cards += [mcard, bcard]
        vis_pts = []
        for st, p, at in visitor(f, i):
            vc, vp = st.card(f, p, at, eye, face=-1); cards.append(vc); vis_pts.append(vp)
        dyn, c = props_bakery(f, i, mpts, vis_pts)
        lamp = dict(lampPos=LAMP, lampK=1.0, lampBoxA0=(-2.35, -0.1, -3.05), lampBoxA1=(2.35, 3.1, -0.14),
                    lampBoxB0=(-1.62, CY - 0.07, -0.16), lampBoxB1=(1.62, 2.36, 0.34), lampCol=(1.0, 0.66, 0.30))
        light = dict(dir=(0.55, 0.78, 0.58), center=(float(target[0]), 1.1, float(target[2])), box=3.2)
    else:
        bcard, bpts = BUDDY.card(f, buddy_pose(f, i), PIER_AT, eye, face=1)
        cards.append(bcard)
        dyn, c = props_harbor(f, i, bpts)
        lamp = dict(lampPos=(0, -5, 0), lampK=0.0, lampBoxA0=(0, 0, 0), lampBoxA1=(0, 0, 0), lampBoxB0=(0, 0, 0), lampBoxB1=(0, 0, 0),
                    lampCol=(1.0, 0.66, 0.30))
        light = dict(dir=(0.5, 0.8, 0.55), center=(0.3, 0.8, 0.0), box=3.6)
    r.set_dynamic(dyn)
    gx, lit, glow = gold_look(f, c)
    cc = c if c is not None else np.array([0.0, -9.0, 0.0])
    look = dict(lamp, dimK=1.0, glintX=gx, goldLit=lit, coinC=tuple(cc), coinR=0.046, glowWorld=cc + np.array([0, 0.0, 0.02]),
                glowK=glow, glowR=0.06, lineW=2.6, wlK=0.30)
    cam = dict(eye=eye, target=target, fov=fov, near=0.05, far=80.0)
    img, _ = r.render(cam, cards, light, look)
    return img

def main(argv):
    from PIL import Image, ImageDraw
    cmd = argv[1] if len(argv) > 1 else 'sheet'
    if cmd == 'stills':
        out = argv[2]; os.makedirs(out, exist_ok=True)
        for f in map(int, argv[3:]):
            Image.fromarray(frame(f)).save(os.path.join(out, f'f{f:04d}.png')); print('still', f, flush=True)
    elif cmd == 'sheet':
        out = argv[2]; os.makedirs(os.path.dirname(os.path.abspath(out)), exist_ok=True)
        frames = list(map(int, argv[3:])) or [0, 15, 45, 90] + [s + 25 for s in SH[1:]] + [N - 1]
        tw = 216; th = int(tw * H / W); cols = 7; rows = (len(frames) + cols - 1) // cols
        sheet = Image.new('RGB', (cols * tw, rows * th), (12, 18, 53)); d = ImageDraw.Draw(sheet)
        for k, f in enumerate(frames):
            im = Image.fromarray(frame(f)).resize((tw, th), Image.LANCZOS)
            x, y = (k % cols) * tw, (k // cols) * th; sheet.paste(im, (x, y))
            t = f'f{f} {f / FPS:.1f}s'; d.rectangle([x + 3, y + 3, x + 8 + 7 * len(t), y + 18], fill=(20, 14, 8)); d.text((x + 5, y + 5), t, fill=(244, 236, 214))
        sheet.save(out); print('sheet', out)
    elif cmd == 'video':
        out = argv[2]; os.makedirs(os.path.dirname(os.path.abspath(out)), exist_ok=True)
        a, b = (int(argv[3]), int(argv[4])) if len(argv) > 4 else (0, N)
        p = subprocess.Popen(['ffmpeg', '-y', '-loglevel', 'error', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}',
                              '-r', str(FPS), '-i', '-', '-c:v', 'libx264', '-preset', 'medium', '-crf', '17', '-pix_fmt', 'yuv420p', out],
                             stdin=subprocess.PIPE)
        for f in range(a, b):
            p.stdin.write(frame(f).tobytes())
            if f % 60 == 0: print('frame', f, flush=True)
        p.stdin.close(); p.wait(); print('video', out)

if __name__ == '__main__':
    main(sys.argv)
