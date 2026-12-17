"""Gilded Hybrid example: "The Candy Coin", a 29-second 9:16 short with Kokoro narration, sound and gold word captions.

Reuses the sari-sari store set from the demo, with a story told by the gilded-hybrid story-and-narration
rules: hook in the first 3 s, the doubter's line, three escalations, the viewer's question, the twist,
a plain explanation, and a last line that calls back to the hook. The voice's line timings (voice.json),
Nena's talking mouth and the word captions (words.json) all come from the recorded Kokoro audio.

The whole short, from the kit's top folder (out/ is made for you):
    python -m hybrid.voice_kokoro stories/gold_coin_sample                       # 1 voice.wav, voice.json, words.json (optional: they ship)
    python stories/gold_coin_sample/scene.py video out/candy_coin_silent.mp4     # 2 pictures, no captions
    python stories/gold_coin_sample/sound.py out/candy_coin_mix.wav              # ambience and sound effects (no music), -14 LUFS mix
    python -m hybrid.captions out/candy_coin_silent.mp4 stories/gold_coin_sample/words.json out/candy_coin_9x16.mp4 --audio out/candy_coin_mix.wav

Checks while working:
    python stories/gold_coin_sample/scene.py sheet out/sheet.png
    python stories/gold_coin_sample/scene.py stills out/stills 0 120 300
Set HYB_CAPTIONS=scroll to draw the older vellum scroll into the pictures instead of word captions.
"""
import os, sys, math, json, subprocess, importlib.util
import numpy as np
import cairo

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, '..', '..'))
sys.path.insert(0, ROOT)
_spec = importlib.util.spec_from_file_location('demo', os.path.join(ROOT, 'stories', 'sari_sari_demo', 'scene.py'))
demo = importlib.util.module_from_spec(_spec); _spec.loader.exec_module(demo)

from hybrid.gl3d import Renderer, Builder, Card, translate, rot_z, rot_x, auto_dof, set_look, hexc
from gcc import acting, lipsync
from gcc.core import draw_scroll

W, H, FPS = 1080, 1920, 30
SS = int(os.environ.get('HYB_SS', '2'))
lerp, clamp, eio, prog = demo.lerp, demo.clamp, demo.eio, demo.prog
P, LAMP, COUNTER_Y, COIN_SPOT, COIN_R = demo.P, demo.LAMP, demo.COUNTER_Y, np.array(demo.COIN_SPOT), demo.COIN_R

# ---------------------------------------------------------------- voice: timings and mouths from the audio
VOICE = json.load(open(os.path.join(HERE, 'voice.json')))
N = int(math.ceil(VOICE['total'] * FPS))
FR = lambda t: int(round(t * FPS))
LINES = [(FR(l['start']), FR(l['end']), l['text']) for l in VOICE['lines']]
L = [(a, b) for a, b, _ in LINES]            # L[i] = (start frame, end frame) of line i

_samples, _sr = lipsync.load_audio(os.path.join(HERE, 'voice.wav'), 16000)
def _track(i):
    a, b = VOICE['lines'][i]['start'], VOICE['lines'][i]['end']
    return lipsync.MouthTrack.from_samples(_samples[int(a * _sr):int(b * _sr)], _sr, FPS, start_frame=FR(a))
TALK = lipsync.Dialogue({'nena': [_track(i) for i, l in enumerate(VOICE['lines']) if l['who'] == 'nena']})

# beats
LAND = 24                       # the coin lands on the counter
TAKE = L[0][1] - 22             # Nena's take on "fainted"
PICK = (L[3][0] + 2, L[3][0] + 16)
ESC = [L[4][0], L[4][0] + 36, L[4][0] + 76]      # heavy / a king's face / older than her grandmother
LAY = (L[8][0] + 2, L[8][0] + 18)
CANDY = L[9][0] - 4
DIM = (N - 26, N - 6)

# ---------------------------------------------------------------- acting
def sched(f, keys, fade=6):
    """keys: [(frame, function f -> pose)]; eases from one to the next over `fade` frames."""
    i = max([j for j, k in enumerate(keys) if k[0] <= f] or [0])
    cur = keys[i][1](f)
    if i > 0 and f - keys[i][0] < fade:
        return acting.blend(keys[i - 1][1](f), cur, eio((f - keys[i][0]) / fade))
    return cur

def nena_pose(f):
    sp = TALK.at('nena', f)
    def took(f):
        k, pop = acting.take(f, TAKE)
        p = acting.perform(f, 'react', 'shocked', seed=8, attention=(2, 1), hit_react=0.6 * clamp(k))
        p['eyes'] = max(p.get('eyes', 0), pop); return p
    def laughing(f):
        p = acting.perform(f, 'joke', 'laughing', seed=8); p.update(acting.laugh(f, L[1][0], dur=1.2)); return p
    keys = [
        (0, lambda f: acting.perform(f, 'listen', 'neutral', seed=8, attention=(2, 1))),
        (LAND + 4, lambda f: acting.perform(f, 'listen', 'surprised', seed=8, attention=(1, 2))),
        (TAKE, took),
        (L[1][0], laughing),
        (L[2][0], lambda f: acting.perform(f, 'scold', 'smug', speech=sp, seed=8, attention=(2, 1))),
        (PICK[0], lambda f: acting.perform(f, 'awe', 'thinking', seed=8, gesture='raise', attention=(1, -3))),
        (ESC[0], lambda f: acting.perform(f, 'awe', 'surprised', seed=8, gesture='raise', attention=(1, -3))),
        (ESC[2], lambda f: acting.perform(f, 'awe', 'shocked', seed=8, gesture='raise', attention=(0, -3))),
        (L[5][0], lambda f: acting.perform(f, 'listen', 'thinking', seed=8, gesture='hold_out', attention=(2, 1))),
        (L[7][0], lambda f: acting.perform(f, 'awe', 'awe', seed=8, gesture='hold_out', attention=(0, 0))),
        (LAY[0], lambda f: acting.perform(f, 'react', 'shocked', seed=8, gesture='reach', attention=(1, 2))),
        (L[9][0], lambda f: acting.perform(f, 'plead', 'pleading', seed=8, gesture='both_up', attention=(2, 1))),
    ]
    return sched(f, keys)

def boy_pose(f):
    keys = [
        (0, lambda f: acting.perform(f, 'speak', 'happy', seed=3, gesture='reach')),
        (LAND + 6, lambda f: acting.perform(f, 'idle', 'happy', seed=3)),
        (TAKE, lambda f: acting.perform(f, 'react', 'surprised', seed=3)),
        (L[1][0], lambda f: acting.perform(f, 'listen', 'deadpan', seed=3)),
        (L[2][1], lambda f: acting.perform(f, 'listen', 'neutral', seed=3, attention=(-1, -3))),
        (L[5][0], lambda f: acting.perform(f, 'idle', 'sly', seed=3, gesture='shrug')),
        (L[7][0], lambda f: acting.perform(f, 'listen', 'happy', seed=3)),
        (L[8][0], lambda f: acting.perform(f, 'react', 'surprised', seed=3)),
        (CANDY, lambda f: acting.perform(f, 'idle', 'joy', seed=3, gesture='hold_out')),
    ]
    p = sched(f, keys); p['legs'] = 0.06
    return p

NENA_AT, BOY_AT = np.array([-0.28, 0.0, -0.6]), np.array([0.5, 0.0, 0.62])

# ---------------------------------------------------------------- shots (cut between them, one move inside each)
SHOTS = [   # start frame, [(t 0..1, eye, target, fov)], track the coin with the target (0..1)
    (0,        [(0, (0.7, 1.42, 4.1), (0.1, 1.14, -0.2), 38), (1, (0.12, 1.4, 3.7), (0.1, 1.15, -0.2), 37)], 0),
    (L[1][0] - 3, [(0, (0.05, 1.42, 1.6), (-0.22, 1.33, -0.6), 40), (1, (-0.2, 1.4, 1.35), (-0.25, 1.35, -0.6), 38)], 0),
    (L[3][0] - 3, [(0, (0.15, 1.36, 2.6), (-0.2, 1.36, -0.6), 40), (0.35, (0.08, 1.42, 2.4), (-0.16, 1.4, -0.6), 37),
                   (1, (0.04, 1.45, 2.2), (-0.15, 1.42, -0.6), 35)], 0.0),
    (L[5][0] - 3, [(0, (1.25, 1.55, 4.6), (0.1, 1.2, -0.2), 42), (1, (1.0, 1.5, 3.9), (0.1, 1.2, -0.2), 41)], 0),
    (L[6][0] - 3, [(0, (0.88, 1.02, 2.05), (0.47, 1.0, 0.62), 38), (1, (0.76, 1.0, 1.75), (0.47, 1.0, 0.62), 36)], 0),
    (L[7][0] - 3, [(0, (0.9, 1.4, 2.9), (0.05, 1.28, -0.2), 40), (1, (-0.35, 1.42, 2.7), (0.05, 1.28, -0.2), 40)], 0),
    (L[8][0] - 3, [(0, (0.4, 1.4, 3.0), (0.05, 1.3, -0.3), 40), (1, (0.6, 2.3, 7.9), (0.0, 1.7, -0.3), 44)], 0),
    (L[9][0] - 3, [(0, (0.75, 1.32, 3.0), (0.12, 1.1, -0.1), 40), (1, (0.55, 1.22, 2.35), (0.15, 1.05, -0.05), 38)], 0),
    (DIM[0] - 14, [(0, (0.32, 1.08, 1.15), (0.22, 0.90, 0.09), 36), (1, (0.3, 1.0, 0.74), (0.22, 0.885, 0.10), 35)], 0),
]
CUTS = [s[0] for s in SHOTS[1:]]

def shot_cam(f):
    i = max(j for j, s in enumerate(SHOTS) if s[0] <= f)
    a = SHOTS[i][0]; b = SHOTS[i + 1][0] if i + 1 < len(SHOTS) else N
    t = clamp((f - a) / max(1, b - a))
    ks = SHOTS[i][1]
    j = max(k for k in range(len(ks)) if ks[k][0] <= t) if t < ks[-1][0] else len(ks) - 2
    j = min(j, len(ks) - 2)
    u = clamp((t - ks[j][0]) / max(1e-6, ks[j + 1][0] - ks[j][0]))
    u = lerp(u, eio(u), 0.6)
    mix = lambda x, y: np.asarray(x, float) * (1 - u) + np.asarray(y, float) * u
    fov = lerp(ks[j][3], ks[j + 1][3], u)
    if i == 2:   # the escalation: a small push on each new fact
        for e in ESC: fov -= 2.5 * eio(prog(f, e, e + 8))
    return mix(ks[j][1], ks[j + 1][1]), mix(ks[j][2], ks[j + 1][2]), fov, SHOTS[i][2] * clamp((t - 0.25) / 0.4), i

# ---------------------------------------------------------------- props
def props(coin_pos, tilt, candy_pos, face_cam=0.0):
    b = Builder()
    b.cylinder(0, 0, 0, COIN_R, 0.008, P['gold'], segs=28, oid=251, xf=translate(*coin_pos) @ rot_x(face_cam) @ rot_z(tilt))
    if candy_pos is not None:
        x, y, z = candy_pos
        b.sphere(x, y, z, 0.03, 0.03, 0.022, P['coral'], segs=14, rings=8)
        for s in (-1, 1):
            b.box(x + s * 0.03, y - 0.014, z - 0.006, x + s * 0.058, y + 0.014, z + 0.006, P['lemon'])
    return b.array()

R = None
def renderer():
    global R
    if R is None:
        R = Renderer(W, H, ss=SS); R.load_set(demo.build_set())
    return R

def frame(f):
    r = renderer()
    eye, target, fov, follow, shot = shot_cam(f)
    cards = [Card(demo.SKY, np.array([-16.0, -1.0, -22.0]), np.array([1.0, 0, 0]), np.array([0, 1.0, 0]), (32.0, 18.6), unlit=True, card_id=254),
             Card(demo.SIGN, np.array([-1.75, 2.97 + 0.08, 0.13]), np.array([1.0, 0, 0]), np.array([0, 1.0, 0]), (3.5, 0.5), card_id=200, casts=False)]
    ncard, npts = demo.NENA.card(f, nena_pose(f), NENA_AT, eye, face=1)
    bcard, bpts = demo.BOY.card(f, boy_pose(f), BOY_AT, eye, face=-1)
    cards += [ncard, bcard]
    nhand, bhand = np.asarray(npts['hand']), np.asarray(bpts['hand'])
    # the coin: boy's hand -> counter -> Nena's raised hand -> counter
    held = nhand + np.array([0.0, 0.03, 0.02])
    if f < LAND:
        k = eio(prog(f, 6, LAND)); coin = bhand * (1 - k) + COIN_SPOT * k + np.array([0, 0.05 * math.sin(math.pi * k), 0.02 * (1 - k)]); tilt = 1.1 * (1 - k)
    elif f < PICK[0]:
        coin, tilt = COIN_SPOT, 0.0
    elif f < LAY[0]:
        k = eio(prog(f, *PICK)); coin = COIN_SPOT * (1 - k) + held * k + np.array([0, 0.06 * math.sin(math.pi * k), 0]); tilt = 0.25 * k
    else:
        k = eio(prog(f, *LAY)); coin = held * (1 - k) + COIN_SPOT * k; tilt = 0.25 * (1 - k)
    candy = (bhand + np.array([0, 0.02, 0.03])) if f >= CANDY else None
    show = 1.25 * eio(prog(f, PICK[0], PICK[1] + 4)) * (1 - eio(prog(f, *LAY)))   # held up: its face turns to us
    r.set_dynamic(props(coin, tilt, candy, show))
    target = target * (1 - follow) + coin * follow
    cam = dict(eye=eye, target=target, fov=fov, near=0.05, far=60.0)
    # gold: a glint sweeps the coin when it lands, on each escalation fact, and in the closing glow
    c0 = coin[0] * 0.8 + coin[2] * 0.6
    sweeps = [(LAND + 2, 26)] + [(e + 2, 20) for e in ESC] + [(L[8][0] + 4, 24), (DIM[0], 30)]
    gx = -5.0
    for s, d in sweeps:
        if s <= f < s + d: gx = c0 - 0.35 + 0.7 * (f - s) / d
    lit = 0.35 + 0.65 * max([eio(prog(f, s - 3, s + 4)) * (1 - eio(prog(f, s + d, s + d + 10))) for s, d in sweeps] + [0.0])
    if PICK[1] <= f < LAY[0]: lit = max(lit, 0.75)
    dim = 1.0 - 0.5 * eio(prog(f, *DIM))
    glow = 0.5 * eio(prog(f, DIM[0] + 4, DIM[1])) + 0.25 * sum(eio(prog(f, e, e + 4)) * (1 - eio(prog(f, e + 8, e + 22))) for e in ESC)
    look = dict(lampPos=LAMP, lampK=1.0, lampBoxA0=(-2.35, -0.1, -3.05), lampBoxA1=(2.35, 3.1, -0.14),
                lampBoxB0=(-1.62, COUNTER_Y - 0.07, -0.16), lampBoxB1=(1.62, 2.36, 0.34), lampCol=(1.0, 0.66, 0.30), dimK=dim,
                glintX=gx, goldLit=lit, coinC=tuple(coin), coinR=COIN_R, glowWorld=coin + np.array([0, 0.01, 0]),
                glowK=glow, glowR=0.06, lineW=2.6, wlK=0.30)
    # sets v2: lens blur per shot (px at 1080 wide; 0 = sharp), a dark haze deep in the store
    dist = float(np.linalg.norm(target - eye))
    dof = auto_dof(eye, target)
    if shot == 6: dof *= 1.0 - eio(prog(f, SHOTS[6][0], SHOTS[6][0] + 20))      # the pull-back ends sharp
    look.update(set_look(), dof=dof, hazeCol=hexc('2b2540'), hazeK=0.45 if shot != 6 else 0.45 * (1 - eio(prog(f, SHOTS[6][0], N))),
                hazeStart=max(2.0, dist), hazeLen=5.0)
    wide = shot in (0, 3, 6)
    light = dict(dir=(0.55, 0.78, 0.58), center=(0.0, 1.0, -0.5) if wide else (0.1, 1.1, -0.2), box=6.5 if wide else 2.6)
    if shot == 8:
        tk = eio(prog(f, SHOTS[8][0], N - 10))
        light = dict(dir=(0.55, 0.78, 0.58), center=tuple(np.array([0.1, 1.0, -0.2]) * (1 - tk) + np.array([0.2, 0.9, 0.0]) * tk), box=lerp(3.0, 1.6, tk))
    img, _ = r.render(cam, cards, light, look)
    return captions(img, f)

def chunks(text, most=34):
    """Split a line into caption pieces of at most `most` characters, at sentence ends, then commas, then words."""
    import re
    out = []
    for sent in re.findall(r'[^.!?]+[.!?]?', text):
        sent = sent.strip()
        parts = [sent] if len(sent) <= most else [p.strip() for p in re.split(r'(?<=,)\s', sent)]
        for part in parts:
            words = part.split(); n = max(1, math.ceil(len(part) / most))
            goal, cur = len(part) / n, ''            # n pieces of about equal length
            for w_ in words:
                if cur and len(out) < 10 ** 6 and len(cur) + 1 + len(w_) / 2 > goal and n > 1:
                    out.append(cur); cur = w_; n -= 1
                else: cur = (cur + ' ' + w_).strip()
            if cur: out.append(cur)
    return out

def _shown():
    """Each line's caption pieces, timed by their share of the line's characters; a piece stays up until the next."""
    pieces = []
    for a, b, text in LINES:
        cs = chunks(text); tot = sum(len(c) for c in cs); t = a
        for c in cs:
            d = (b - a) * len(c) / tot; pieces.append([int(t), int(t + d), c]); t += d
    for i in range(len(pieces) - 1): pieces[i][1] = pieces[i + 1][0] - 1
    pieces[-1][1] = N + 30
    return [tuple(p) for p in pieces]
SHOWN = _shown()

CAPTIONS = os.environ.get('HYB_CAPTIONS', 'words')   # 'words': burn word captions after the mix (hybrid.captions); 'scroll': old vellum scroll

def captions(img, f):
    if CAPTIONS != 'scroll': return img
    h, w = img.shape[:2]
    surf = cairo.ImageSurface(cairo.FORMAT_RGB24, w, h)
    buf = np.frombuffer(surf.get_data(), np.uint8).reshape(h, surf.get_stride() // 4, 4)
    buf[:, :w, 0] = img[..., 2]; buf[:, :w, 1] = img[..., 1]; buf[:, :w, 2] = img[..., 0]
    surf.mark_dirty()
    ctx = cairo.Context(surf); ctx.set_line_join(cairo.LINE_JOIN_ROUND)
    draw_scroll(ctx, f, SHOWN, span=(0, N + 30), w=960, size=46)
    surf.flush()
    out = np.frombuffer(surf.get_data(), np.uint8).reshape(h, surf.get_stride() // 4, 4)[:, :w, [2, 1, 0]]
    return np.ascontiguousarray(out)

def main(argv):
    from PIL import Image, ImageDraw
    cmd = argv[1] if len(argv) > 1 else 'sheet'
    if cmd == 'stills':
        out = argv[2]; os.makedirs(out, exist_ok=True)
        for f in map(int, argv[3:]):
            Image.fromarray(frame(f)).save(os.path.join(out, f'f{f:04d}.png')); print('still', f, flush=True)
    elif cmd == 'sheet':
        out = argv[2]; os.makedirs(os.path.dirname(os.path.abspath(out)), exist_ok=True)
        frames = list(map(int, argv[3:])) or [10, 40, 125, 170, 215, 270, 310, 395, 450, 500, 600, 740, 790, 835, N - 4]
        tw = 270; th = int(tw * H / W); cols = 5; rows = (len(frames) + cols - 1) // cols
        sheet = Image.new('RGB', (cols * tw, rows * th), (12, 18, 53)); d = ImageDraw.Draw(sheet)
        for i, f in enumerate(frames):
            im = Image.fromarray(frame(f)).resize((tw, th), Image.LANCZOS)
            x, y = (i % cols) * tw, (i // cols) * th; sheet.paste(im, (x, y))
            t = f'f{f} {f / FPS:.1f}s'; d.rectangle([x + 4, y + 4, x + 10 + 7 * len(t), y + 20], fill=(20, 14, 8)); d.text((x + 7, y + 6), t, fill=(244, 236, 214))
            print('sheet frame', f, flush=True)
        sheet.save(out); print('sheet', out)
    elif cmd == 'video':
        out = argv[2]; os.makedirs(os.path.dirname(os.path.abspath(out)), exist_ok=True)
        p = subprocess.Popen(['ffmpeg', '-y', '-loglevel', 'error', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}',
                              '-r', str(FPS), '-i', '-', '-c:v', 'libx264', '-preset', 'slow', '-crf', '17', '-pix_fmt', 'yuv420p', out],
                             stdin=subprocess.PIPE)
        for f in range(N):
            p.stdin.write(frame(f).tobytes())
            if f % 60 == 0: print('frame', f, flush=True)
        p.stdin.close(); p.wait(); print('video', out)

if __name__ == '__main__':
    main(sys.argv)
