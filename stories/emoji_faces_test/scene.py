"""Gilded Hybrid test: emoji faces and the dizzy face, an 11.5-second 9:16 short.

Every face change here comes from an emoji written in lines.json, timed by the voice's words.json
(gcc.emoji.emoji_tracks). Nothing in this file names a face for Nena; the boy only gets a starting face.
    😶 neutral, 🤔 thinking, 😮 surprised, 😧 dread, 😤 annoyed, 😵‍💫 dizzy, @boy😂 laughing, 😠 angry

From the kit's top folder (out/ is made for you):
    python -m hybrid.voice_kokoro stories/emoji_faces_test                      # 1 voice + words (optional: they ship)
    python stories/emoji_faces_test/scene.py video out/emoji_silent.mp4         # 2 pictures
    python stories/emoji_faces_test/sound.py out/emoji_mix.wav                  # 3 sound and the -14 LUFS mix
    python -m hybrid.captions out/emoji_silent.mp4 stories/emoji_faces_test/words.json out/emoji_faces_9x16.mp4 --audio out/emoji_mix.wav
    python stories/emoji_faces_test/scene.py sheet out/emoji_sheet.png         # contact sheet, one frame per face
"""
import os, sys, math, json, importlib.util
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, '..', '..'))
sys.path.insert(0, ROOT)
_spec = importlib.util.spec_from_file_location('demo', os.path.join(ROOT, 'stories', 'sari_sari_demo', 'scene.py'))
demo = importlib.util.module_from_spec(_spec); _spec.loader.exec_module(demo)

from hybrid.gl3d import Renderer, Builder, Card, translate, rot_x, rot_y
from gcc import acting, lipsync
from gcc.emoji import emoji_tracks, face_beats

W, H, FPS = 1080, 1920, 30
SS = int(os.environ.get('HYB_SS', '2'))
lerp, clamp, eio, prog = demo.lerp, demo.clamp, demo.eio, demo.prog
P, LAMP, COUNTER_Y, COIN_SPOT, COIN_R = demo.P, demo.LAMP, demo.COUNTER_Y, np.array(demo.COIN_SPOT), demo.COIN_R

# ---------------------------------------------------------------- voice, mouths and emoji faces
VOICE = json.load(open(os.path.join(HERE, 'voice.json')))
N = int(math.ceil(VOICE['total'] * FPS))
FR = lambda t: int(round(t * FPS))
L = [(FR(l['start']), FR(l['end'])) for l in VOICE['lines']]

_samples, _sr = lipsync.load_audio(os.path.join(HERE, 'voice.wav'), 16000)
def _track(i):
    a, b = VOICE['lines'][i]['start'], VOICE['lines'][i]['end']
    return lipsync.MouthTrack.from_samples(_samples[int(a * _sr):int(b * _sr)], _sr, FPS, start_frame=FR(a))
TALK = lipsync.Dialogue({'nena': [_track(i) for i, l in enumerate(VOICE['lines']) if l['who'] == 'nena']})

LINES_JSON, WORDS_JSON = os.path.join(HERE, 'lines.json'), os.path.join(HERE, 'words.json')
FACES = emoji_tracks(LINES_JSON, WORDS_JSON, FPS, start={'boy': 'happy'})
BEATS = {face: FR(t) for t, who, face in face_beats(LINES_JSON, WORDS_JSON)}   # face name -> frame (for camera and sound)
DIZZY, LAUGH, ANGRY = BEATS['dizzy'], BEATS['laughing'], BEATS['angry']
ROUNDS = [BEATS['thinking'], BEATS['surprised'], BEATS['dread']]
FALL = (DIZZY - 6, DIZZY + 16)          # the coin slows and falls flat as her eyes start to spin
DIM = (N - 18, N - 2)

# ---------------------------------------------------------------- acting (gestures and gaze only; faces come from the emojis)
def coin_spin(f):
    """Angle the coin has turned, and how upright it stands (1 on edge, 0 flat)."""
    rate = 0.62 * (1 - eio(prog(f, FALL[0] - 30, FALL[1])))           # radians a frame, slowing as it falls
    ang = sum(0.62 * (1 - eio(prog(g, FALL[0] - 30, FALL[1]))) for g in range(0, f)) if f < FALL[1] + 1 else 0.0
    up = 1 - eio(prog(f, *FALL))
    return ang, up, rate

def nena_pose(f):
    face = FACES['nena']; name = face.name_at(f)
    # eyes follow the spinning coin, faster on each "round", until the dizzy spiral takes over
    k = clamp(prog(f, ROUNDS[0], ROUNDS[0] + 20)) * (1 - eio(prog(f, DIZZY - 4, DIZZY + 4)))
    sp = 0.18 + 0.08 * sum(f >= r for r in ROUNDS)
    gaze = (2.2 * math.cos(f * sp) * k + 1.0 * (1 - k), 2.0 + 1.0 * math.sin(f * sp) * k)
    gesture = {'thinking': 'think', 'annoyed': 'point', 'angry': 'hips', 'dread': 'hug_self'}.get(name, 'rest')
    intent = 'speak' if L[2][0] <= f < L[2][1] else 'listen'
    p = acting.perform(f, intent, face, speech=TALK.at('nena', f), seed=8, attention=gaze, gesture=gesture)
    return p

def boy_pose(f):
    p = acting.perform(f, 'idle', FACES['boy'], seed=3, gesture='reach' if f < 20 else 'rest', attention=(-1.5, 2))
    if f >= LAUGH: p.update(acting.laugh(f, LAUGH, dur=1.6))
    p['legs'] = 0.06
    return p

NENA_AT, BOY_AT = np.array([-0.28, 0.0, -0.6]), np.array([0.5, 0.0, 0.62])

# ---------------------------------------------------------------- shots (a cut on each new face, one small move inside)
SHOTS = [   # start frame, (eye, target, fov) at the start and the end of the shot
    (0,           ((0.75, 1.32, 3.5), (0.0, 1.08, -0.2), 40), ((0.5, 1.3, 3.15), (0.0, 1.1, -0.2), 39)),
    (L[1][0] - 3, ((0.25, 1.28, 1.95), (-0.12, 1.18, -0.35), 42), ((0.15, 1.3, 1.75), (-0.14, 1.2, -0.38), 40)),
    (L[2][0] - 3, ((0.02, 1.46, 1.55), (-0.25, 1.37, -0.6), 38), ((-0.05, 1.45, 1.4), (-0.26, 1.37, -0.6), 37)),
    (DIZZY - 3,   ((-0.22, 1.43, 0.78), (-0.27, 1.40, -0.6), 36), ((-0.24, 1.42, 0.62), (-0.27, 1.40, -0.6), 35)),
    (LAUGH - 3,   ((0.95, 1.2, 2.75), (0.18, 1.12, 0.0), 40), ((0.85, 1.2, 2.5), (0.18, 1.14, 0.0), 39)),   # boy laughs, Nena still dizzy behind
    (ANGRY - 3,   ((0.08, 1.43, 1.25), (-0.26, 1.38, -0.6), 37), ((0.04, 1.43, 1.05), (-0.26, 1.38, -0.6), 36)),
]

def shot_cam(f):
    i = max(j for j, s in enumerate(SHOTS) if s[0] <= f)
    a = SHOTS[i][0]; b = SHOTS[i + 1][0] if i + 1 < len(SHOTS) else N
    u = eio(clamp((f - a) / max(1, b - a)))
    (e0, t0, v0), (e1, t1, v1) = SHOTS[i][1], SHOTS[i][2]
    mix = lambda x, y: np.asarray(x, float) * (1 - u) + np.asarray(y, float) * u
    fov = lerp(v0, v1, u)
    if i == 1:                               # "And round. And round.": a small push on each
        for r in ROUNDS[1:]: fov -= 3.0 * eio(prog(f, r, r + 8))
    eye = mix(e0, e1)
    if i == 3:                               # the dizzy close-up sways a little with her
        eye = eye + np.array([0.025 * math.sin(f * 0.11), 0.012 * math.sin(f * 0.11 - 1.2), 0.0])
    return eye, mix(t0, t1), fov, i

# ---------------------------------------------------------------- props: the spinning coin
def props(f):
    b = Builder()
    ang, up, _ = coin_spin(f)
    tilt = (math.pi / 2) * up                      # on edge -> flat
    lift = COIN_R * math.sin(tilt)
    pos = COIN_SPOT + np.array([0.0, lift, 0.0])
    b.cylinder(0, -0.004, 0, COIN_R, 0.008, P['gold'], segs=28, oid=251, xf=translate(*pos) @ rot_y(ang) @ rot_x(tilt))
    return b.array(), pos

R = None
def renderer():
    global R
    if R is None:
        R = Renderer(W, H, ss=SS); R.load_set(demo.build_set())
    return R

def frame(f):
    r = renderer()
    eye, target, fov, shot = shot_cam(f)
    cards = [Card(demo.SKY, np.array([-16.0, -1.0, -22.0]), np.array([1.0, 0, 0]), np.array([0, 1.0, 0]), (32.0, 18.6), unlit=True, card_id=254),
             Card(demo.SIGN, np.array([-1.75, 2.97 + 0.08, 0.13]), np.array([1.0, 0, 0]), np.array([0, 1.0, 0]), (3.5, 0.5), card_id=200, casts=False)]
    ncard, _ = demo.NENA.card(f, nena_pose(f), NENA_AT, eye, face=1)
    bcard, _ = demo.BOY.card(f, boy_pose(f), BOY_AT, eye, face=-1)
    cards += [ncard, bcard]
    dyn, coin = props(f)
    r.set_dynamic(dyn)
    cam = dict(eye=eye, target=target, fov=fov, near=0.05, far=60.0)
    _, up, rate = coin_spin(f)
    gx = coin[0] * 0.8 + coin[2] * 0.6 - 0.35 + 0.7 * ((f * 0.07) % 1.0) if up > 0.05 else -5.0   # glints while it spins
    dim = 1.0 - 0.45 * eio(prog(f, *DIM))
    look = dict(lampPos=LAMP, lampK=1.0, lampBoxA0=(-2.35, -0.1, -3.05), lampBoxA1=(2.35, 3.1, -0.14),
                lampBoxB0=(-1.62, COUNTER_Y - 0.07, -0.16), lampBoxB1=(1.62, 2.36, 0.34), lampCol=(1.0, 0.66, 0.30), dimK=dim,
                glintX=gx, goldLit=0.55 + 0.3 * up, coinC=tuple(coin), coinR=COIN_R, glowWorld=coin + np.array([0, 0.01, 0]),
                glowK=0.12 * up, glowR=0.06, lineW=2.6, wlK=0.30)
    wide = shot == 0
    light = dict(dir=(0.55, 0.78, 0.58), center=(0.0, 1.0, -0.3) if wide else (-0.1, 1.2, -0.3), box=4.5 if wide else 2.4)
    img, _ = r.render(cam, cards, light, look)
    return img

SHEET = [('neutral', 40), ('thinking', None), ('surprised', None), ('dread', None), ('annoyed', None),
         ('dizzy', None), ('dizzy', 16), ('laughing', None), ('angry', None), ('angry', 'end')]

def sheet_frames():
    out = []
    for name, off in SHEET:
        if off == 'end': out.append((name, N - 20)); continue
        if name == 'neutral': out.append((name, off)); continue
        out.append((name, BEATS[name] + 10 + (off or 0)))
    return out

def main(argv):
    import subprocess
    from PIL import Image, ImageDraw, ImageFont
    cmd = argv[1] if len(argv) > 1 else 'sheet'
    if cmd == 'stills':
        out = argv[2]; os.makedirs(out, exist_ok=True)
        for f in map(int, argv[3:]):
            Image.fromarray(frame(f)).save(os.path.join(out, f'f{f:04d}.png')); print('still', f, flush=True)
    elif cmd == 'sheet':
        out = argv[2]; os.makedirs(os.path.dirname(os.path.abspath(out)), exist_ok=True)
        frames = sheet_frames()
        tw = 270; th = int(tw * H / W); cols = 5; rows = (len(frames) + cols - 1) // cols
        sheet = Image.new('RGB', (cols * tw, rows * th), (12, 18, 53)); d = ImageDraw.Draw(sheet)
        try: font = ImageFont.truetype(os.path.join(ROOT, 'fonts', 'inter', 'Inter-Black.otf'), 18)
        except Exception: font = None
        for i, (name, f) in enumerate(frames):
            im = Image.fromarray(frame(f)).resize((tw, th), Image.LANCZOS)
            x, y = (i % cols) * tw, (i // cols) * th; sheet.paste(im, (x, y))
            t = f'{name}  {f / FPS:.1f}s'
            d.rectangle([x + 4, y + 4, x + 14 + 11 * len(t), y + 28], fill=(20, 14, 8)); d.text((x + 9, y + 6), t, fill=(255, 211, 73), font=font)
            print('sheet frame', name, f, flush=True)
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
