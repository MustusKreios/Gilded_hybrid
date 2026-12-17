"""Gilded Hybrid sound kit: ambience, a music bed and sound effects made in code (no downloads, no paid
services), and the master mix: voice on top, sound effects and ambience under it (no music bed by default:
music_on=True brings the old ducked bed back, about 8 dB under the voice), -14 LUFS, true peak -2 dB (true-peak limiter)
(AAC adds about 0.5 dB, so the finished MP4 stays under -1 dB).

A story's sound.py places the cues and calls master():

    from hybrid import sound as S
    sfx = S.bus(total)
    S.place(sfx, S.coin_drop(), 0.8, gain=0.9, pan=0.2)       # seconds on the film's timeline
    S.master('voice.wav', total, sfx, music_end=28.3, out_path='out/mix.wav')

Effects: coin_drop, tick, shimmer(dur, base_hz), whoosh, take_sting, pluck(hz), boom, crinkle, chirp_bird,
clink, anvil_hit, flag_flutter(dur). Beds: ambience(total), ambience_for(total, [(t0, t1, 'street'|'field'|'night'|'indoor')])
(pass it as master(..., amb=...)), crickets(dur), breeze(dur), music(total, end_t). Filters: lp_fast, hp_fast. Mixing: place, limit, master.
Needs numpy, soundfile and FFmpeg (scipy makes the filters faster but is optional).
"""
import json, math, os, subprocess
import numpy as np

SR = 48000
rng = np.random.default_rng(7)

def bus(total):
    """An empty stereo track the length of the film."""
    return np.zeros((int(total * SR), 2))

def env(n, a, d):
    """Attack a seconds, exponential decay d seconds."""
    t = np.arange(n) / SR
    return np.minimum(1, t / max(a, 1e-4)) * np.exp(-t / d)

def lowpass(x, fc):
    a = math.exp(-2 * math.pi * fc / SR); y = np.empty_like(x); s = 0.0
    for i in range(len(x)): s = (1 - a) * x[i] + a * s; y[i] = s
    return y

def lp_fast(x, fc, passes=2):
    """One-pole low-pass via scipy if present, else the loop."""
    try:
        from scipy.signal import lfilter
        a = math.exp(-2 * math.pi * fc / SR)
        for _ in range(passes): x = lfilter([1 - a], [1, -a], x)
        return x
    except ImportError:
        for _ in range(passes): x = lowpass(x, fc)
        return x

def hp_fast(x, fc): return x - lp_fast(x, fc, 1)

def place(buf, clip, t, gain=1.0, pan=0.0):
    i = int(t * SR); j = min(len(buf), i + len(clip))
    if j <= i: return
    l, r = math.cos((pan + 1) * math.pi / 4), math.sin((pan + 1) * math.pi / 4)
    buf[i:j, 0] += clip[:j - i] * gain * l * 1.414; buf[i:j, 1] += clip[:j - i] * gain * r * 1.414

# ---------------------------------------------------------------- effects
def coin_drop():
    n = int(1.4 * SR); t = np.arange(n) / SR; out = np.zeros(n)
    thunk = lp_fast(rng.standard_normal(int(0.08 * SR)), 900) * env(int(0.08 * SR), 0.001, 0.02) * 4
    out[:len(thunk)] += thunk
    for k, (dt, g) in enumerate(((0.0, 1.0), (0.16, 0.45), (0.27, 0.25), (0.34, 0.12))):   # ring + little bounces
        i = int(dt * SR); m = n - i; tt = t[:m]
        ring = sum(a * np.sin(2 * math.pi * f * tt + k) for f, a in ((2380, 1.0), (3910, 0.6), (5230, 0.45), (7470, 0.25)))
        out[i:] += g * ring * env(m, 0.0005, 0.35 if k == 0 else 0.12) * 0.35
    return out

def tick():
    n = int(0.25 * SR); t = np.arange(n) / SR
    return (np.sin(2 * math.pi * 3100 * t) + 0.5 * np.sin(2 * math.pi * 5400 * t)) * env(n, 0.0005, 0.05) * 0.4

def shimmer(dur=1.2, base=1568.0):
    n = int(dur * SR); out = np.zeros(n); t = np.arange(n) / SR
    notes = [base * 2 ** (s / 12) for s in (0, 4, 7, 12, 16, 19, 24)]
    for k, f in enumerate(notes):
        i = int(k * 0.055 * SR); m = n - i; tt = t[:m]
        out[i:] += (np.sin(2 * math.pi * f * tt) + 0.3 * np.sin(2 * math.pi * f * 2.76 * tt)) * env(m, 0.002, 0.45) * 0.16
    return out

def whoosh(dur=0.45):
    n = int(dur * SR); x = rng.standard_normal(n)
    x = hp_fast(lp_fast(x, 2500), 300)
    shape = np.sin(np.pi * np.linspace(0, 1, n)) ** 2
    return x * shape * 0.5

def take_sting():
    """A quick cartoon pitch drop for the take."""
    n = int(0.5 * SR); t = np.arange(n) / SR
    f = 900 * np.exp(-t * 4.5) + 220
    ph = 2 * math.pi * np.cumsum(f) / SR
    return np.sin(ph) * env(n, 0.005, 0.25) * 0.35

def pluck(f, dur=1.6, bright=0.5):
    """Karplus-Strong plucked string."""
    n = int(dur * SR); p = max(2, int(SR / f))
    buf = rng.uniform(-1, 1, p); out = np.zeros(n)
    for i in range(n):
        out[i] = buf[i % p]
        buf[i % p] = 0.996 * (bright * buf[i % p] + (1 - bright) * buf[(i + 1) % p]) if True else 0
    return out * 0.5

def boom():
    n = int(1.6 * SR); t = np.arange(n) / SR
    f = 70 * np.exp(-t * 1.5) + 42
    return np.sin(2 * math.pi * np.cumsum(f) / SR) * env(n, 0.004, 0.5) * 0.9

def crinkle(dur=0.6):
    n = int(dur * SR); out = np.zeros(n)
    for _ in range(40):
        i = rng.integers(0, n - 800); m = rng.integers(200, 700)
        out[i:i + m] += lp_fast(hp_fast(rng.standard_normal(m), 2500), 8000, 1) * env(m, 0.0012, 0.005) * rng.uniform(0.2, 0.6)
    return out

def chirp_bird():
    n = int(0.18 * SR); t = np.arange(n) / SR
    f = 3200 + 1400 * np.sin(2 * math.pi * 14 * t) + 1200 * t / 0.18
    return np.sin(2 * math.pi * np.cumsum(f) / SR) * env(n, 0.01, 0.06) * 0.12

# effects adapted from the animated-shorts study's synth kit (templates/audio/sfx_gen.py, MIT): small modal
# metal and wood hits and the outdoor beds, rewritten on this kit's own helpers.
def _modal(dur, modes):
    """Sum of decaying sines: modes = [(hz, amp, decay_s)]."""
    n = int(dur * SR); t = np.arange(n) / SR; y = np.zeros(n)
    for f, a, d in modes:
        y += a * np.sin(2 * math.pi * f * t + rng.uniform(0, 6.28)) * np.exp(-t / d)
    return y

def clink(f0=None, bright=1.0):
    """A small metal-on-metal clink: a spear against a shield, a buckle, a chain link."""
    f0 = f0 or math.exp(rng.uniform(math.log(1800), math.log(5200)))
    y = _modal(0.14, [(f0, 1.0, rng.uniform(0.012, 0.03)), (f0 * rng.uniform(2.3, 2.9), 0.5 * bright, 0.01),
                      (f0 * rng.uniform(3.9, 5.1), 0.25 * bright, 0.006)])
    t = np.arange(len(y)) / SR
    y += hp_fast(rng.standard_normal(len(y)), 3000) * np.exp(-t / 0.0008) * 0.4
    return y * 0.35

def anvil_hit(big=1.0):
    """Hammer on an anvil: a bright ring with a dull thump under it."""
    n = int(1.2 * SR); t = np.arange(n) / SR
    ring = _modal(1.2, [(1210, 0.8, 0.35), (2730, 0.5, 0.22), (4410, 0.3, 0.12), (6950, 0.15, 0.06)])
    hit = hp_fast(rng.standard_normal(n), 400) * np.exp(-t / 0.004) * 1.0
    thump = np.sin(2 * math.pi * 95 * t) * np.exp(-t / 0.05) * 0.9
    return (ring * 0.6 + hit + thump) * 0.3 * big

def crickets(dur, voices=3):
    """Night bed: a few crickets, each a pulsed high tone in short chirps."""
    n = int(dur * SR); t = np.arange(n) / SR; y = np.zeros(n)
    for _ in range(voices):
        f = rng.uniform(4200, 4900)
        pulse = (np.sin(2 * math.pi * rng.uniform(28, 34) * t) > 0.2).astype(float)
        chirp = (np.sin(2 * math.pi * rng.uniform(1.6, 2.4) * t + rng.uniform(0, 6.28)) > 0.55).astype(float)
        y += np.sin(2 * math.pi * f * t) * lp_fast(pulse * chirp, 200, 1) * rng.uniform(0.4, 1.0)
    return y * 0.05

def breeze(dur, level=1.0):
    """Open-air bed: soft wind that rises and falls in slow gusts (stereo)."""
    n = int(dur * SR)
    g = 0.6 + 0.4 * np.interp(np.arange(n), np.linspace(0, n, max(2, int(dur / 1.5))), rng.uniform(-1, 1, max(2, int(dur / 1.5))))
    out = np.zeros((n, 2))
    for ch in range(2):
        w = lp_fast(rng.standard_normal(n), 700, 2) * 3.0
        out[:, ch] = w * lp_fast(g, 2, 1) * level * 0.12
    return out

def flag_flutter(dur):
    """Cloth flapping in the wind (banners, tents)."""
    n = int(dur * SR); t = np.arange(n) / SR
    m = 0.5 + 0.5 * np.sin(2 * math.pi * np.cumsum(5.5 + 1.5 * np.sin(2 * math.pi * 0.3 * t)) / SR)
    return hp_fast(lp_fast(rng.standard_normal(n), 3000, 1), 300) * m ** 3 * 0.08

def ambience_for(total, spans):
    """Ambience that follows the story's places: spans = [(t0, t1, kind)], kind 'street' | 'field' | 'night' | 'indoor'.
    field = breeze + a few birds, night = crickets + low breeze, indoor = a quiet room tone. 0.4 s crossfades."""
    NS = int(total * SR); out = np.zeros((NS, 2))
    for t0, t1, kind in spans:
        d = max(0.1, t1 - t0 + 0.8); n = int(d * SR)
        if kind == 'night':
            c = crickets(d); bed = breeze(d, 0.5); bed[:, 0] += c; bed[:, 1] += np.roll(c, 700)
        elif kind == 'field':
            bed = breeze(d)
            k = 0.5
            while k < d - 0.5:
                for j in range(rng.integers(1, 3)): place(bed, chirp_bird(), k + j * 0.2, 0.8, rng.uniform(-0.8, 0.8))
                k += rng.uniform(3.0, 6.0)
        elif kind == 'indoor':
            x = lp_fast(rng.standard_normal(n), 180, 3) * 3; bed = np.stack([x, np.roll(x, 500)], 1) * 0.06
        else:
            bed = ambience(d)
        fade = np.clip(np.minimum(np.arange(n), n - np.arange(n)) / (0.4 * SR), 0, 1)
        i0 = int(max(0, t0 - 0.4) * SR); j = min(NS, i0 + n)
        out[i0:j] += bed[:j - i0] * fade[:j - i0, None]
    return out

# ---------------------------------------------------------------- beds
def ambience(total):
    """Street air: low rumble that breathes slowly, with a few bird chirps."""
    NS = int(total * SR)
    x = lp_fast(rng.standard_normal(NS), 260, 3) * 6
    wob = 0.75 + 0.25 * np.sin(2 * math.pi * np.arange(NS) / SR / 7.0)
    st = np.stack([x * wob, np.roll(x, 900) * wob], 1) * 0.10
    t = 0.7
    while t < total - 1:
        c = chirp_bird()
        for k in range(rng.integers(1, 4)): place(st, c, t + k * 0.22, 1.0, rng.uniform(-0.8, 0.8))
        t += rng.uniform(2.5, 5.0)
    return st

def music(total, end_t, bpm=96):
    """Soft plucked pentatonic ostinato (96 bpm), with a low pluck on each bar, until end_t seconds."""
    NS = int(total * SR); beat = 60 / bpm; out = np.zeros((NS, 2))
    scale = [261.6, 293.7, 329.6, 392.0, 440.0, 523.3]
    pattern = [0, 2, 4, 3, 5, 3, 2, 4]
    bars = [130.8, 110.0, 146.8, 98.0]
    cache = {}
    def pl(f, dur, bright):
        k = (round(f, 1), dur, bright)
        if k not in cache: cache[k] = pluck(f, dur, bright)
        return cache[k]
    i = 0; t = 0.15
    while t < end_t:
        f = scale[pattern[i % 8]]
        place(out, pl(f, 1.2, 0.45), t, 0.22, 0.35 if i % 2 else -0.35)
        if i % 8 == 0: place(out, pl(bars[(i // 8) % 4], 2.4, 0.6), t, 0.42, 0.0)
        t += beat / 2; i += 1
    return out

def voice_env(v):
    e = np.abs(v); e = lp_fast(e, 6, 2); e = e / (e.max() + 1e-9)
    return e

def true_peaks(x, over=4):
    """Per-sample peak of the 4x oversampled signal (the 'true peak' that codecs and meters see)."""
    n = len(x); X = np.fft.rfft(x, axis=0)
    up = np.fft.irfft(X, n * over, axis=0) * over
    return np.abs(up).reshape(n, over, -1).max(axis=(1, 2))

def limit(x, ceil, look_s=0.004, true_peak=False):
    """Look-ahead peak limiter: gain never lets a sample (or with true_peak, the oversampled wave) pass ceil."""
    a = true_peaks(x) if true_peak else np.abs(x).max(1); L = max(1, int(look_s * SR))
    env = np.lib.stride_tricks.sliding_window_view(np.pad(a, (L, L)), 2 * L + 1).max(1)
    g = np.minimum(1.0, ceil / (env + 1e-12))
    c = np.cumsum(np.pad(g, (L, L), constant_values=1.0)); g2 = (c[2 * L:] - c[:-2 * L]) / (2 * L)
    g = np.minimum(g, np.concatenate([g2, np.ones(len(g) - len(g2))])[:len(g)])
    return x * g[:, None]

def master(voice_wav, total, sfx, music_end=None, out_path=None, music_fade=0.7, music_gain=1.4, amb_gain=0.28, sfx_gain=0.8,
           lufs=-14.0, tp=-2.0, music_on=False, ambience_on=True, amb=None):
    """Voice + ambience + ducked music + sfx bus -> out_path (48 kHz stereo WAV) at `lufs`, true peak `tp`.
    tp defaults to -2 dB so the AAC encode in hybrid.captions still lands at or under -1 dB."""
    import soundfile as sf
    NS = int(total * SR)
    raw, sr = sf.read(voice_wav)
    if raw.ndim > 1: raw = raw.mean(1)
    voice = np.interp(np.arange(NS) / SR, np.arange(len(raw)) / sr, raw)
    ve = voice_env(voice)
    if amb is None: amb = ambience(total) if ambience_on else np.zeros((NS, 2))      # amb: e.g. ambience_for(total, spans)
    amb = np.asarray(amb)[:NS]
    if len(amb) < NS: amb = np.vstack([amb, np.zeros((NS - len(amb), 2))])
    if music_end is None: music_end = total
    mus = music(total, music_end) if music_on else np.zeros((NS, 2))   # no music bed unless asked (Kreios, Dec 17 2026)
    mus *= (1.0 - 0.62 * np.clip(ve * 3, 0, 1))[:, None]                       # ducked under the voice
    mus *= np.clip((music_end + 0.6 - np.arange(NS) / SR) / music_fade, 0, 1)[:, None]
    sfx = np.stack([lp_fast(sfx[:NS, 0], 12000, 1), lp_fast(sfx[:NS, 1], 12000, 1)], 1)   # soft top: clicks stay under the peak target
    mix = np.stack([voice, voice], 1) + mus * music_gain + amb * amb_gain + sfx * sfx_gain
    mix /= np.abs(mix).max() + 1e-9; mix *= 0.7
    tmp = out_path + '.pre.wav'
    def measure(path):
        err = subprocess.run(['ffmpeg', '-hide_banner', '-i', path, '-af', f'loudnorm=I={lufs}:TP={tp}:LRA=11:print_format=json',
                              '-f', 'null', '-'], capture_output=True, text=True).stderr
        return json.loads(err[err.rindex('{'):err.rindex('}') + 1])
    sf.write(tmp, mix.astype(np.float32), SR)
    ceil = 10 ** ((float(measure(tmp)["input_i"]) + abs(lufs) + tp - 1.0) / 20)   # 1 dB under the peak target after the loudness gain
    mix = limit(mix, ceil)
    sf.write(tmp, mix.astype(np.float32), SR)
    # linear gain to the loudness target, then a true-peak limiter, then one small loudness touch-up
    for _ in range(6):
        off = lufs - float(measure(tmp)["input_i"])
        if abs(off) < 0.1: break
        mix = mix * 10 ** (off / 20)
        mix = limit(mix, 10 ** (tp / 20), true_peak=True)
        sf.write(tmp, mix.astype(np.float32), SR)
    os.makedirs(os.path.dirname(os.path.abspath(out_path)), exist_ok=True)
    sf.write(out_path, mix.astype(np.float32), SR, subtype='PCM_24')
    os.remove(tmp); print('mix', out_path)
    return out_path
