"""Gilded Cosmos Cutout: character acting for the cutout rig (story-agnostic).

Turns "what the character feels and does" into rig pose keys:
    pose = act(f, 'afraid', gesture='shield', talk=mouth.at(f), seed=2)
    figure(ctx, x, y, pose=pose, f=f, look=HERO)

Pieces:
  EXPRESSIONS  face + body attitude per emotion (brow, brow_tilt, smile, lid, head, lean).
               Any emotion can also be given as an emoji (act(f, '😱')); gcc.emoji has the map.
  wobble()     the slow dizzy head circle (the 'dizzy' face adds it by itself).
  GESTURES     arm poses (armN / armF) for common actions.
  idle()       breathing sway + seeded blinks so held shots never freeze.
  walk()       stride cycle (legs + counter-swinging arms) and a body bob to add to y.
  Track        keyframes with ease-in-out between them, for acting changes inside a shot.
  blend()      mix two poses.
Rules of thumb (from the house acting notes): change expression on the beat the line turns,
hold it at least 12 frames, lead with the eyes and brows, then head, then arms;
small overshoot only on appear. Never animate everything at once.
"""
import math, random
from .core import clamp, lerp, eio, prog

# face/body attitude. lid = how shut the eyes rest (0 open .. 0.45 heavy).
EXPRESSIONS = {
    'neutral':    dict(brow=0, brow_tilt=0, smile=0.0, lid=0.0, head=0.0, lean=0.0),
    'happy':      dict(brow=2, brow_tilt=-0.2, smile=0.9, lid=0.15, head=-0.05, lean=-0.02),
    'joy':        dict(brow=4, brow_tilt=-0.3, smile=1.0, lid=0.1, head=-0.12, lean=-0.04),
    'sad':        dict(brow=1, brow_tilt=-1.0, smile=-0.8, lid=0.3, head=0.18, lean=0.06),
    'angry':      dict(brow=-3, brow_tilt=1.2, smile=-0.6, lid=0.2, head=0.06, lean=0.08),
    'afraid':     dict(brow=5, brow_tilt=-1.1, smile=-0.5, lid=0.0, head=-0.1, lean=-0.1),
    'surprised':  dict(brow=7, brow_tilt=0.0, smile=0.0, lid=0.0, head=-0.14, lean=-0.06),
    'determined': dict(brow=-2, brow_tilt=0.8, smile=-0.1, lid=0.12, head=0.04, lean=0.06),
    'thinking':   dict(brow=2, brow_tilt=-0.4, smile=-0.15, lid=0.2, head=0.12, lean=0.0),
    'tired':      dict(brow=-1, brow_tilt=-0.3, smile=-0.3, lid=0.42, head=0.2, lean=0.08),
    'proud':      dict(brow=1, brow_tilt=0.2, smile=0.5, lid=0.25, head=-0.16, lean=-0.06),
    'awe':        dict(brow=6, brow_tilt=-0.5, smile=0.2, lid=0.0, head=-0.22, lean=-0.05),
    'sly':        dict(brow=-1, brow_tilt=0.6, smile=0.6, lid=0.3, head=0.08, lean=0.03),
    # comedy
    'deadpan':    dict(brow=-1, brow_tilt=0.0, smile=0.0, lid=0.38, head=0.0, lean=0.0),
    'smug':       dict(brow=0, brow_tilt=0.5, smile=0.7, lid=0.32, head=-0.14, lean=-0.05),
    'annoyed':    dict(brow=-2, brow_tilt=0.7, smile=-0.35, lid=0.3, head=0.05, lean=0.02),
    'embarrassed': dict(brow=3, brow_tilt=-0.7, smile=0.25, lid=0.2, head=0.16, lean=0.04, blush=0.9),
    'nervous':    dict(brow=4, brow_tilt=-0.8, smile=0.3, lid=0.0, head=0.06, lean=0.03, sweat=0.8),
    'shocked':    dict(brow=8, brow_tilt=0.0, smile=-0.2, lid=0.0, head=-0.16, lean=-0.1, eyes=1.0),
    'laughing':   dict(brow=3, brow_tilt=-0.4, smile=1.0, lid=0.42, head=-0.18, lean=-0.06),
    'disgusted':  dict(brow=-2, brow_tilt=0.9, smile=-0.7, lid=0.28, head=0.1, lean=0.06),
    # drama, sympathy
    'hurt':       dict(brow=3, brow_tilt=-1.0, smile=-0.6, lid=0.22, head=0.14, lean=0.05),
    'crying':     dict(brow=4, brow_tilt=-1.2, smile=-0.9, lid=0.35, head=0.22, lean=0.08, tear=0.9),
    'pleading':   dict(brow=5, brow_tilt=-1.1, smile=-0.3, lid=0.0, head=-0.06, lean=0.06),
    'guilty':     dict(brow=2, brow_tilt=-0.8, smile=-0.4, lid=0.3, head=0.24, lean=0.06),
    'relieved':   dict(brow=2, brow_tilt=-0.4, smile=0.5, lid=0.3, head=0.06, lean=-0.02),
    'loving':     dict(brow=2, brow_tilt=-0.5, smile=0.6, lid=0.25, head=0.1, lean=0.03),
    'dread':      dict(brow=4, brow_tilt=-1.0, smile=-0.45, lid=0.0, head=0.08, lean=0.06, eyes=0.5),
    'resolve':    dict(brow=-2, brow_tilt=0.5, smile=-0.15, lid=0.1, head=-0.04, lean=0.05),
    # comedy: spiral eyes that turn slowly, a slack wavy mouth and a slow head circle (wobble)
    'dizzy':      dict(brow=3, brow_tilt=-0.5, smile=-0.25, lid=0.0, head=0.0, lean=0.0, dizzy=1.0),
}
# extra face keys some emotions carry (rig draws them; 0 = off)
FACE_EXTRAS = ('eyes', 'blush', 'sweat', 'tear', 'dizzy')

def _face(e):
    """An emotion as a full face dict: a name, an emoji (gcc.emoji), a dict of face keys, or None.
    Missing extras are 0, so a change into or out of 'dizzy' or 'crying' fades instead of popping."""
    if isinstance(e, dict): d = e
    elif isinstance(e, str) and e in EXPRESSIONS: d = EXPRESSIONS[e]
    elif isinstance(e, str):
        from .emoji import face_for
        d = EXPRESSIONS.get(face_for(e) or 'neutral', EXPRESSIONS['neutral'])
    else: d = EXPRESSIONS['neutral']
    out = dict(EXPRESSIONS['neutral']); out.update({k: 0.0 for k in FACE_EXTRAS}); out.update(d)
    return out

def wobble(f, k=1.0, fps=30, rate=0.55, seed=0):
    """Dizzy head wobble: the head rolls in a slow circle (about 0.55 turns a second) and the body sways
    a little behind it. Returns extra pose keys to add (head, lean); k 0..1 scales it."""
    if k <= 0: return dict(head=0.0, lean=0.0)
    t = f / fps * 2 * math.pi * rate + random.Random(seed).uniform(0, 6.28)
    return dict(head=0.11 * k * math.sin(t), lean=0.035 * k * math.sin(t - 1.2))

# arm poses: (shoulder angle, elbow bend). Rig faces +x; 1.45 hangs down, 0 points forward, -1.5 straight up.
GESTURES = {
    'rest':     dict(armN=(1.45, -0.15), armF=(1.6, -0.1)),
    'point':    dict(armN=(-0.15, -0.05), armF=(1.55, -0.1)),
    'reach':    dict(armN=(0.1, -0.1), armF=(0.35, -0.2)),
    'raise':    dict(armN=(-1.45, -0.05), armF=(1.55, -0.1)),
    'both_up':  dict(armN=(-1.2, -0.2), armF=(-1.5, -0.15)),
    'cast':     dict(armN=(-0.05, -0.1), armF=(0.1, -0.15)),
    'push':     dict(armN=(0.12, -0.25), armF=(0.05, -0.2)),
    'shield':   dict(armN=(-0.6, -1.6), armF=(-0.2, -1.4)),
    'heart':    dict(armN=(0.9, -2.2), armF=(1.5, -0.1)),
    'think':    dict(armN=(1.0, -2.5), armF=(1.2, -1.6)),
    'shrug':    dict(armN=(0.9, -1.4), armF=(0.8, -1.3)),
    'beckon':   dict(armN=(0.4, -1.3), armF=(1.55, -0.1)),
    'hold_out': dict(armN=(0.6, -0.6), armF=(0.7, -0.7)),
    'wave':     dict(armN=(-1.0, -0.9), armF=(1.55, -0.1)),
    'facepalm': dict(armN=(-0.2, -2.5), armF=(1.55, -0.1)),
    'hips':     dict(armN=(1.9, -2.2), armF=(1.9, -2.0)),
    'arms_crossed': dict(armN=(1.0, -2.0), armF=(1.1, -1.9)),
    'plead':    dict(armN=(0.3, -1.7), armF=(0.4, -1.6)),
    'cover_mouth': dict(armN=(0.2, -2.6), armF=(1.55, -0.1)),
    'hug_self': dict(armN=(0.7, -2.3), armF=(0.8, -2.2)),
    'present':  dict(armN=(0.5, -0.2), armF=(1.6, -0.1)),
}

# intents from the house acting rule: body attitude per job in the scene (lean, crouch, head, gesture).
INTENTS = {
    'idle':    dict(gesture='rest'),
    'listen':  dict(gesture='rest', lean=-0.03, head=0.1),
    'speak':   dict(gesture='present', lean=0.05),
    'awe':     dict(gesture='hold_out', lean=-0.07, head=-0.18),
    'dread':   dict(gesture='hug_self', lean=0.05, crouch=0.25),
    'resolve': dict(gesture='rest', lean=0.04, head=-0.04),
    'cast':    dict(gesture='cast', lean=0.08),
    'hit':     dict(gesture='shield', lean=-0.14, crouch=0.2),
    'flee':    dict(gesture='reach', lean=0.16),
    'joke':    dict(gesture='present', lean=0.03, head=-0.06),
    'react':   dict(gesture='rest', lean=-0.06),
    'plead':   dict(gesture='plead', lean=0.08, crouch=0.15),
    'sulk':    dict(gesture='arms_crossed', lean=-0.02, head=0.16),
    'scold':   dict(gesture='point', lean=0.1, head=0.02),
}

def blend(a, b, t):
    """Mix two pose dicts key by key (numbers and tuples ease; other values switch at t=0.5)."""
    out = dict(a)
    for k, vb in b.items():
        va = a.get(k, vb)
        if isinstance(vb, (int, float)) and isinstance(va, (int, float)): out[k] = lerp(va, vb, t)
        elif isinstance(vb, tuple) and isinstance(va, tuple) and len(va) == len(vb) and all(isinstance(x, (int, float)) for x in vb):
            out[k] = tuple(lerp(x, y, t) for x, y in zip(va, vb))
        else: out[k] = vb if t >= 0.5 else va
    return out

LID = (0.5, 1.0, 1.0, 0.5)     # a blink, frame by frame: half, shut, shut, half (the study's measured blink)

def blinks(f, seed=0, fps=30, every=(0.5, 2.3), dur=4, shape=LID):
    """Seeded natural blinks: returns 0..1 eyelid closure for frame f.
    Default: the study's 4-frame blink (LID) every 0.5-2.3 s. every=(2.4, 5.0), dur=5, shape=None is the old soft blink."""
    r = random.Random(seed * 7919 + 17); t = r.uniform(0, every[1]) * fps
    if shape: dur = len(shape)
    while t < f + dur:
        if t <= f < t + dur:
            if shape: return shape[int(f - t)]
            k = (f - t) / dur; return math.sin(math.pi * k) ** 0.7
        t += r.uniform(*every) * fps
    return 0.0

def swap_blink(f, track):
    """A blink across every expression change of an emotion Track: the lids shut while the face changes."""
    if not isinstance(track, Track): return 0.0
    bf = track.bf or 6
    for k, (fk, _) in enumerate(track.keys[1:], 1):
        n = f - (fk - bf // 2 - 2)
        if 0 <= n < len(LID): return LID[n]
    return 0.0

def strike(f, hit, wind=3, hold=6, burst=5):
    """The study's action timing for a thrust, swing or stamp that lands on frame `hit` (the word's onset):
    a short wind-up, a held wind-up of ~6 frames, a 1-frame strike, then a 4-5 frame burst.
    Returns (anticip 0..1, out 0..1, burst 0..1): anticip pulls back, out is the extension, burst drives a flash or ring."""
    a0 = hit - 1 - hold - wind
    if f < a0: return 0.0, 0.0, 0.0
    if f < hit - 1 - hold: return eio((f - a0) / wind), 0.0, 0.0
    if f < hit: return 1.0, 0.0, 0.0                      # held back
    n = f - hit
    if n < burst: return 0.0, 1.0, 1.0 - n / burst
    return 0.0, 1.0 - eio((n - burst) / 12.0), 0.0        # settle back over 12 frames

def loll(f, at, amount=0.21, go=9, hold=20, back=9):
    """A head loll beat (about 12 degrees): tip over 9 frames, hold 20, come back over 9. Add to pose['head']."""
    n = f - at
    if n < 0 or n >= go + hold + back: return 0.0
    if n < go: return amount * eio(n / go)
    if n < go + hold: return amount
    return amount * (1 - eio((n - go - hold) / back))

def idle(f, seed=0, amount=1.0, fps=30):
    """Breathing sway, a little head drift and blinks. Add on top of any held pose."""
    r = random.Random(seed); ph = r.uniform(0, 6.28)
    br = math.sin(f / fps * 2 * math.pi * 0.25 + ph)          # ~4 s breath
    return dict(lean=0.012 * br * amount, head=0.02 * math.sin(f / fps * 0.9 + ph) * amount,
                blink=blinks(f, seed, fps), armN_add=(0.03 * br * amount, 0.0), armF_add=(0.03 * br * amount, 0.0))

STEP = 11            # frames per step (the study: 9-12)
BOB = 0.04           # body bob as a share of figure height (the study: 3-7 %), lowest at contact
FIG_H = 250.0        # figure height in rig pixels

def walk(f, speed=1.0, stride=0.55, fps=30, phase=0.0, step=STEP):
    """Stride cycle. Returns (pose, dy). Add dy to the figure's y; move x yourself (~ 4.5 px/frame at speed 1).
    One step every `step` frames; the body is lowest when a foot plants (legs apart) and highest as the legs pass,
    and it leans into the walk 1-7 degrees with speed."""
    t = (f / step) * math.pi * min(1.6, max(0.6, speed)) + phase
    s = math.sin(t)
    lean = -math.radians(1.0 + 6.0 * clamp((speed - 0.5) / 1.0))
    pose = dict(legs=stride * s, armN=(1.45 - 0.35 * s, -0.25), armF=(1.6 + 0.35 * s, -0.2), lean=lean)
    return pose, -abs(math.cos(t)) * BOB * FIG_H * min(1.2, speed)

def act(f, emotion='neutral', gesture=None, intensity=1.0, talk=None, seed=0, idle_amount=1.0, extra=None):
    """One call -> full pose: emotion (face + attitude), gesture (arms), idle life, talking mouth.
    emotion: a name ('dizzy'), an emoji ('😵‍💫'), a face dict, or a Track (emoji_track) read at f.
    talk: dict from lipsync (mouth, mouth_w) or None. extra: dict merged last (your own overrides)."""
    swap = 0.0
    if isinstance(emotion, Track): swap = swap_blink(f, emotion); emotion = emotion.at(f)
    e = _face(emotion)
    base = _face('neutral')
    face = blend(base, e, intensity)
    pose = dict(brow=face['brow'], brow_tilt=face['brow_tilt'], smile=face['smile'],
                head=face['head'], lean=face['lean'])
    for k in FACE_EXTRAS:
        if k in e: pose[k] = e[k] * clamp(intensity)
    pose.update(GESTURES.get(gesture or 'rest', GESTURES['rest']))
    if idle_amount:
        i = idle(f, seed, idle_amount)
        pose['lean'] += i['lean']; pose['head'] += i['head']
        pose['armN'] = (pose['armN'][0] + i['armN_add'][0], pose['armN'][1])
        pose['armF'] = (pose['armF'][0] + i['armF_add'][0], pose['armF'][1])
        pose['blink'] = max(face['lid'], i['blink'])
    else:
        pose['blink'] = max(face['lid'], blinks(f, seed))     # a still body still blinks
    pose['blink'] = max(pose['blink'], swap)
    dz = pose.get('dizzy', 0.0)
    if dz > 0:                                              # dizzy: the head circles slowly
        w = wobble(f, dz, seed=seed); pose['head'] += w['head']; pose['lean'] += w['lean']
    if talk:
        pose['mouth'] = talk.get('mouth', 0.0); pose['mouth_w'] = talk.get('mouth_w', 1.0)
        if pose['mouth'] > 0.1: pose['smile'] *= 0.5        # speech flattens the resting curve
        pose['head'] += 0.025 * pose['mouth']                 # tiny nod on stressed syllables
    if extra: pose.update(extra)
    return pose

class Track:
    """Keyframed acting: Track([(0, 'neutral'), (40, 'afraid'), (90, 'determined')]) for emotions,
    or Track([(0, {'armN': (1.4, 0)}), (30, {'armN': (-1.2, 0)})]) for any pose keys.
    at(f) eases between neighbouring keys over `blend_frames` (default: the whole gap)."""
    def __init__(self, keys, blend_frames=None):
        self.keys = sorted(keys, key=lambda k: k[0]); self.bf = blend_frames
    def _val(self, v):
        if isinstance(v, str) and v in GESTURES: return GESTURES[v]
        if isinstance(v, str): return _face(v)                 # an emotion name or an emoji
        return v
    def at(self, f):
        ks = self.keys
        if f <= ks[0][0]: return dict(self._val(ks[0][1]))
        for (fa, va), (fb, vb) in zip(ks, ks[1:]):
            if fa <= f < fb:
                start = fa if self.bf is None else max(fa, fb - self.bf)
                return blend(self._val(va), self._val(vb), eio(prog(f, start, fb)))
        return dict(self._val(ks[-1][1]))
    def name_at(self, f):
        """The key name in force at f (for emotions given by name)."""
        cur = self.keys[0][1]
        for fa, v in self.keys:
            if f >= fa: cur = v
        return cur

def act_track(f, emotions, gestures=None, talk=None, seed=0, extra=None):
    """Like act(), but emotions and gestures are Tracks, so changes ease in over time."""
    face = emotions.at(f) if isinstance(emotions, Track) else _face(emotions)
    arms = gestures.at(f) if isinstance(gestures, Track) else GESTURES.get(gestures or 'rest')
    pose = act(f, 'neutral', None, talk=talk, seed=seed)
    pose.update(brow=face.get('brow', 0), brow_tilt=face.get('brow_tilt', 0), smile=face.get('smile', 0) * (0.5 if talk and talk.get('mouth', 0) > 0.1 else 1))
    pose['head'] += face.get('head', 0); pose['lean'] += face.get('lean', 0)
    pose['blink'] = max(face.get('lid', 0), pose['blink'])
    pose['armN'] = arms['armN']; pose['armF'] = arms['armF']
    for k in FACE_EXTRAS:
        if face.get(k): pose[k] = face[k]
    if face.get('dizzy', 0) > 0:
        w = wobble(f, face['dizzy'], seed=seed); pose['head'] += w['head']; pose['lean'] += w['lean']
    if extra: pose.update(extra)
    return pose


# ---------------------------------------------------------------- the house acting state
def perform(f, intent='idle', emotion='neutral', energy=0.35, weight=0.5, speech=None,
            hit_react=0.0, anticip=0.0, attention=None, gesture=None, seed=0, fps=30, extra=None, still=False):
    """The acting state from the house rule, mapped onto rig pose keys.
    intent    what the body is doing (INTENTS), emotion: the face (an EXPRESSIONS name, an emoji, or a Track)
    energy    0..1 size of breath, sway and blink rate; weight 0..1 heavier = slower, smaller settles
    speech    a lipsync frame dict (mouth, mouth_w) or a plain 0..1 mouth-open number
    hit_react 0..1 flinch away; anticip 0..1 wind-up opposite to the action
    attention (dx, dy) where the eyes look, in pupil pixels (about -3..3).
    still     True for extras: no breathing or sway (the study: extras stay still except on cue), blinks only."""
    it = INTENTS.get(intent, INTENTS['idle'])
    talk = speech if isinstance(speech, dict) else (dict(mouth=float(speech), mouth_w=1.0) if speech else None)
    amt = (0.4 + 1.6 * energy) * (1.15 - 0.6 * weight)
    pose = act(f, emotion, gesture or it.get('gesture'), talk=talk, seed=seed, idle_amount=0.0 if still else amt)
    pose['lean'] += it.get('lean', 0.0); pose['head'] += it.get('head', 0.0)
    pose['crouch'] = it.get('crouch', 0.0)
    if anticip:
        pose['lean'] -= 0.12 * anticip; pose['crouch'] += 0.25 * anticip
        pose['armN'] = (pose['armN'][0] + 0.5 * anticip, pose['armN'][1] - 0.4 * anticip)
    if hit_react:
        pose['lean'] -= 0.2 * hit_react; pose['head'] -= 0.15 * hit_react
        pose['blink'] = max(pose['blink'], 0.6 * hit_react); pose['brow'] += 4 * hit_react
    if attention: pose['look'] = tuple(attention)
    if extra: pose.update(extra)
    return pose

# ---------------------------------------------------------------- comedy and drama timing
def take(f, t0, fps=30, anticip_s=0.12, snap_s=0.06, hold_s=0.8, settle_s=0.35):
    """A comic 'take' (the reaction to a surprise): small dip down, snap up past the pose, hold, settle.
    Returns k in 0..1 (how far into the reaction pose) and pop (overshoot 0..1 for wide eyes or a head jolt).
        k, pop = take(f, beat)
        pose = blend(act(f, 'neutral'), act(f, 'shocked'), k); pose['eyes'] = max(pose.get('eyes', 0), pop)"""
    t = (f - t0) / fps
    if t < 0: return 0.0, 0.0
    if t < anticip_s: return -0.15 * eio(t / anticip_s), 0.0
    t -= anticip_s
    if t < snap_s: k = eio(t / snap_s); return lerp(-0.15, 1.1, k), k
    t -= snap_s
    if t < settle_s: return lerp(1.1, 1.0, eio(t / settle_s)), 1.0 - 0.4 * eio(t / settle_s)
    return 1.0, 0.6 if t < hold_s else 0.6 * (1 - eio((t - hold_s) / 0.4))

def double_take(f, t0, fps=30, gap_s=0.5):
    """Look, look away (nothing registers), then the real take. Returns (look_x, k, pop)."""
    t = (f - t0) / fps
    first = eio(clamp(t / 0.15)) * (1 - eio(clamp((t - 0.35) / 0.15)))
    k, pop = take(f, t0 + (0.5 + gap_s) * fps, fps)
    return 3.0 * max(first, clamp(k)), k, pop

def beat_pause(t_line_end, pause_s=0.6, fps=30):
    """Frame where a reaction should land after a line: comedy wants a short beat of silence (0.4..0.8 s),
    sympathy wants a longer hold (1.0..2.0 s). Returns a frame number."""
    return int(round((t_line_end + pause_s) * fps))

def sob(f, t0, fps=30, k=1.0):
    """Shoulder shudders for crying, a few small breaths per second. Returns extra pose keys."""
    t = (f - t0) / fps
    if t < 0: return {}
    s = math.sin(t * 2 * math.pi * 2.6) * math.exp(-max(0, t - 3) / 2)
    return dict(crouch=0.08 * k + 0.05 * k * abs(s), head=0.04 * k * s)

def laugh(f, t0, fps=30, k=1.0, dur=1.4):
    """Laugh shake: head bobs and the mouth pops open on each 'ha'. Returns extra pose keys incl. mouth."""
    t = (f - t0) / fps
    if t < 0 or t > dur: return {}
    env = math.sin(math.pi * t / dur); h = abs(math.sin(t * 2 * math.pi * 4.2))
    return dict(mouth=0.75 * env * h * k, mouth_w=1.15, head=-0.1 * env * k - 0.04 * h * env, smile=1.0, blink=0.45 * env)
