"""Gilded Cosmos Cutout: talking mouths (story-agnostic lip sync).

Two ways to drive figure(..., pose={'mouth': ..., 'mouth_w': ...}):

1. From the voice audio (best). Any file ffmpeg reads (wav, mp3, m4a):
       mt = MouthTrack.from_audio('lines/hero_03.wav', fps=30, start_frame=420)
       pose = act(f, 'happy', talk=mt.at(f))
   Loudness opens the jaw; brightness picks the shape: dark vowels round ('O'),
   hissy consonants narrow and wide ('S/E'), quiet gaps close.

2. From the text alone (no audio yet, animatics, background chatter):
       mt = MouthTrack.from_text('We leave at first light.', start_frame=420, end_frame=500)

Tracks save to JSON (mt.save / MouthTrack.load) so audio analysis runs once.
Only the character who is speaking gets a track; everyone else keeps a closed mouth.
"""
import json, math, re, subprocess
import numpy as np

def load_audio(path, sr=16000):
    """Decode any audio file to mono float32 at sr using ffmpeg. Returns (samples, sr)."""
    raw = subprocess.run(['ffmpeg', '-v', 'error', '-i', path, '-f', 'f32le', '-ac', '1', '-ar', str(sr), '-'],
                         check=True, capture_output=True).stdout
    return np.frombuffer(raw, np.float32).copy(), sr

def _frames(samples, sr, fps):
    hop = sr / fps; n = int(math.ceil(len(samples) / hop))
    win = int(hop * 1.5)
    out = []
    for i in range(n):
        c = int(i * hop + hop / 2); a = max(0, c - win // 2); b = min(len(samples), a + win)
        out.append(samples[a:b] if b > a else np.zeros(1, np.float32))
    return out

def analyse(samples, sr, fps=30, gate=0.08, attack=0.6, release=0.35, max_open=1.0):
    """Per-frame mouth values from audio. Returns list of dicts {mouth, mouth_w}."""
    fr = _frames(samples, sr, fps)
    rms = np.array([float(np.sqrt(np.mean(x.astype(np.float64) ** 2))) for x in fr])
    zcr = np.array([float(np.mean(np.abs(np.diff(np.sign(x))) > 0)) if len(x) > 1 else 0.0 for x in fr])
    ref = np.percentile(rms[rms > 0], 95) if np.any(rms > 0) else 1.0
    level = np.clip(rms / (ref + 1e-9), 0, 1.2)
    level = np.where(level < gate, 0.0, (level - gate) / (1 - gate))
    out, cur = [], 0.0
    for lv, z in zip(level, zcr):
        target = min(max_open, lv ** 0.6)
        cur += (target - cur) * (attack if target > cur else release)
        # brightness -> shape: low zcr = voiced dark vowel (round), high = sibilant (narrow + wide)
        if z > 0.28: o, w = cur * 0.45, 1.3
        elif z < 0.06: o, w = cur, 0.75
        else: o, w = cur, 1.0
        out.append(dict(mouth=round(float(o), 3), mouth_w=round(float(w), 3)))
    # never hold one open shape for long: add a tiny jaw chatter on sustained loud runs
    run = 0
    for i, d in enumerate(out):
        run = run + 1 if d['mouth'] > 0.5 else 0
        if run > 6: d['mouth'] = round(d['mouth'] * (0.8 + 0.2 * math.cos(run * 1.3)), 3)
    return out

_VOWEL = re.compile(r"[aeiouy]+", re.I)

def text_frames(text, n_frames):
    """Fake but readable mouth timing from text: one jaw pulse per vowel group,
    shapes from the vowel (o/u round, e/i wide), closes for m/b/p and at punctuation."""
    words = re.findall(r"[\w']+|[.,;:!?]", text)
    units = []   # (weight, shape) per syllable or pause
    for w in words:
        if w in '.,;:!?':
            units.append((2.5 if w in '.!?' else 1.5, None)); continue
        for g in _VOWEL.findall(w) or ['a']:
            v = g[0].lower()
            shape = 0.72 if v in 'ou' else (1.25 if v in 'ei' else 1.0)
            units.append((1.0, shape))
        if re.search(r'[mbp]$', w, re.I): units.append((0.35, 'closed'))
        units.append((0.25, None))   # word gap
    tot = sum(u[0] for u in units) or 1
    out = [dict(mouth=0.0, mouth_w=1.0) for _ in range(n_frames)]
    t = 0.0
    for wgt, shp in units:
        a = int(t / tot * n_frames); b = max(a + 1, int((t + wgt) / tot * n_frames)); t += wgt
        if shp is None or shp == 'closed': continue
        for i in range(a, min(b, n_frames)):
            k = (i - a + 0.5) / (b - a)
            out[i] = dict(mouth=round(0.75 * math.sin(math.pi * k) ** 0.8 * (0.85 if shp != 1.0 else 1.0), 3), mouth_w=shp)
    return out

class MouthTrack:
    """Per-frame mouth values placed on the film's timeline."""
    def __init__(self, values, start_frame=0):
        self.values = values; self.start = int(start_frame)
    @property
    def end(self): return self.start + len(self.values)
    def at(self, f):
        """dict(mouth, mouth_w) for frame f; closed outside the track."""
        i = int(f) - self.start
        if 0 <= i < len(self.values): return self.values[i]
        return dict(mouth=0.0, mouth_w=1.0)
    @classmethod
    def from_audio(cls, path, fps=30, start_frame=0, **kw):
        s, sr = load_audio(path); return cls(analyse(s, sr, fps, **kw), start_frame)
    @classmethod
    def from_samples(cls, samples, sr, fps=30, start_frame=0, **kw):
        return cls(analyse(samples, sr, fps, **kw), start_frame)
    @classmethod
    def from_text(cls, text, start_frame, end_frame):
        return cls(text_frames(text, max(1, int(end_frame - start_frame))), start_frame)
    def save(self, path):
        json.dump(dict(start=self.start, values=self.values), open(path, 'w'))
    @classmethod
    def load(cls, path):
        d = json.load(open(path)); return cls(d['values'], d['start'])

class Dialogue:
    """Several speakers: Dialogue({'hero': [track, track], 'elder': [track]}).at('hero', f)."""
    def __init__(self, tracks): self.tracks = tracks
    def at(self, who, f):
        for t in self.tracks.get(who, []):
            if t.start <= f < t.end: return t.at(f)
        return dict(mouth=0.0, mouth_w=1.0)
    def speaking(self, f):
        return [w for w, ts in self.tracks.items() if any(t.start <= f < t.end and t.at(f)['mouth'] > 0.05 for t in ts)]
