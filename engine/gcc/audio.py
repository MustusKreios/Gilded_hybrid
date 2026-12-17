"""Gilded Cosmos Cutout: sound effects, ambience and the final mix (story-agnostic).

Mix rule (adapted from the house storybook-sfx rule): narration is king. Music sits low and
ducks under the voice, effects sit under the voice too, ambience is a quiet bed, and the whole
mix is normalised to about -14 LUFS for web video.

    from gcc import audio
    cues = [audio.Cue('sfx/door.wav', at=3.2, gain_db=-8),
            *audio.cues_from_spell(spell, charge='sfx/hum.wav', cast='sfx/whoosh.wav', impact='sfx/boom.wav')]
    audio.mix('out/mix.wav', narration='vo.wav', music='bed.wav', ambience='cave.wav', cues=cues, duration=12.0)
    audio.mux('out/silent.mp4', 'out/mix.wav', 'out/final.mp4')

No sound files of your own yet? audio.synth_kit('sfx/') writes a small free set made from
numbers (chime, bell, frame drum, whoosh, low hum, paper rustle, page turn, drone bed) so a
draft can be mixed straight away. Swap them for recorded or generated sounds later.
"""
import math, os, random, subprocess, wave
from dataclasses import dataclass
import numpy as np

SR = 48000

@dataclass
class Cue:
    path: str
    at: float                 # seconds from film start
    gain_db: float = -10.0    # under the narration by default
    pitch_var: float = 0.08   # +/- random pitch so repeats don't sound identical (0 = off)
    seed: int = 0
    fade_out: float = 0.0     # seconds of fade at the cue's end (0 = none)

def cues_from_spell(spell, charge=None, cast=None, impact=None, gain_db=-9.0, seed=0):
    """Three sound hooks for an fx.Spell: onCharge, onCast, onImpact. Impact gets +3 dB."""
    t = spell.cues(); out = []
    for i, (k, p) in enumerate((('charge', charge), ('cast', cast), ('impact', impact))):
        if p: out.append(Cue(p, t[k], gain_db + (3 if k == 'impact' else 0) * spell.intensity, seed=seed + i))
    return out

# ---------------------------------------------------------------- the mix
def _dur(path):
    out = subprocess.run(['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', path],
                         capture_output=True, text=True).stdout.strip()
    return float(out) if out else 0.0

def mix(out, narration=None, music=None, ambience=None, cues=(), duration=None,
        music_db=-20.0, ambience_db=-26.0, duck=True, lufs=-14.0, narration_delay=0.0, polish_vo=True, run=True):
    """Build and run one ffmpeg filter graph. Returns the ffmpeg command (list).
    duration defaults to the narration length + 1.5 s. Missing files raise an error early."""
    for p in [narration, music, ambience] + [c.path for c in cues]:
        if p and not os.path.exists(p): raise FileNotFoundError(p)
    if duration is None:
        duration = (_dur(narration) + narration_delay + 1.5) if narration else 10.0
    ins, fl, bus = [], [], []
    ins_files = []
    def inp(p, loop=False):
        ins_files.append(p)
        if loop: ins.extend(['-stream_loop', '-1'])
        ins.extend(['-i', p]); return len(ins_files) - 1
    fmt = f'aresample={SR},aformat=sample_fmts=fltp:channel_layouts=stereo'
    vo = None
    if narration:
        i = inp(narration); d = int(narration_delay * 1000)
        pol = ',highpass=f=80,acompressor=threshold=-18dB:ratio=2.8:attack=12:release=120:makeup=2' if polish_vo else ''
        fl.append(f'[{i}:a]{fmt}{pol},adelay={d}|{d},apad,atrim=0:{duration}[vo]'); vo = 'vo'
    if music:
        i = inp(music, loop=True)
        fl.append(f'[{i}:a]{fmt},atrim=0:{duration},volume={music_db}dB,afade=t=in:d=1.5,afade=t=out:st={max(0, duration - 2.5)}:d=2.5[mu0]')
        if vo and duck:
            fl.append('[vo]asplit=2[vo][vok]')
            fl.append('[mu0][vok]sidechaincompress=threshold=0.04:ratio=7:attack=40:release=320[mu]')
        else: fl.append('[mu0]anull[mu]')
        bus.append('mu')
    if ambience:
        i = inp(ambience, loop=True)
        fl.append(f'[{i}:a]{fmt},atrim=0:{duration},volume={ambience_db}dB,afade=t=in:d=2,afade=t=out:st={max(0, duration - 2)}:d=2[amb]')
        bus.append('amb')
    for n, c in enumerate(cues):
        i = inp(c.path); d = int(max(0, c.at) * 1000)
        r = random.Random(c.seed * 7919 + n); k = 1 + r.uniform(-c.pitch_var, c.pitch_var) if c.pitch_var else 1.0
        chain = f'[{i}:a]{fmt}'
        if abs(k - 1) > 1e-4: chain += f',asetrate={int(SR * k)},aresample={SR}'
        if c.fade_out: chain += f',areverse,afade=t=in:d={c.fade_out},areverse'
        chain += f',volume={c.gain_db}dB,adelay={d}|{d}[s{n}]'
        fl.append(chain); bus.append(f's{n}')
    if vo: bus.insert(0, 'vo')
    if not bus: raise ValueError('nothing to mix')
    lab = ''.join(f'[{b}]' for b in bus)
    fl.append(f'{lab}amix=inputs={len(bus)}:normalize=0:dropout_transition=0,atrim=0:{duration},'
              f'loudnorm=I={lufs}:TP=-1.0:LRA=11,aresample={SR}[out]')
    cmd = ['ffmpeg', '-y', '-v', 'error', *ins, '-filter_complex', ';'.join(fl), '-map', '[out]',
           '-ar', str(SR), '-ac', '2', out]
    if run:
        os.makedirs(os.path.dirname(os.path.abspath(out)), exist_ok=True)
        subprocess.run(cmd, check=True)
        L = loudness(out)   # one-pass loudnorm drifts on short or sparse mixes: trim to target
        if L is not None and abs(L - lufs) > 0.5:
            tmp = out + '.tmp.wav'
            subprocess.run(['ffmpeg', '-y', '-v', 'error', '-i', out, '-af', f'volume={lufs - L:.2f}dB,alimiter=limit=0.891:level=false',
                            '-ar', str(SR), tmp], check=True)
            os.replace(tmp, out)
    return cmd

def mux(video, audio_path, out):
    """Put a mixed track on a silent render (video stream copied, audio AAC 192k)."""
    subprocess.run(['ffmpeg', '-y', '-v', 'error', '-i', video, '-i', audio_path, '-map', '0:v', '-map', '1:a',
                    '-c:v', 'copy', '-c:a', 'aac', '-b:a', '192k', '-shortest', '-movflags', '+faststart', out], check=True)
    return out

def loudness(path):
    """Measured integrated loudness (LUFS) of a file, for checking the mix."""
    r = subprocess.run(['ffmpeg', '-hide_banner', '-i', path, '-af', 'ebur128=peak=true', '-f', 'null', '-'],
                       capture_output=True, text=True).stderr
    vals = [l for l in r.splitlines() if l.strip().startswith('I:')]
    return float(vals[-1].split()[1]) if vals else None

# ---------------------------------------------------------------- free synthesized sounds
def write_wav(path, x, sr=SR):
    x = np.asarray(x, dtype=np.float64)
    if x.ndim == 1: x = np.stack([x, x], 1)
    pk = np.max(np.abs(x)) or 1; x = x / pk * 0.89
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    with wave.open(path, 'wb') as w:
        w.setnchannels(2); w.setsampwidth(2); w.setframerate(sr)
        w.writeframes((x * 32767).astype('<i2').tobytes())
    return path

def _t(sec): return np.arange(int(sec * SR)) / SR

def chime(f0=880.0, sec=2.4):
    t = _t(sec); x = np.zeros_like(t)
    for k, a, d in ((1, 1, 1.0), (2.76, 0.5, 0.6), (5.4, 0.25, 0.35), (8.9, 0.12, 0.2)):
        x += a * np.sin(2 * np.pi * f0 * k * t) * np.exp(-t / d)
    return x * (1 - np.exp(-t / 0.002))

def bell(f0=220.0, sec=4.0):
    t = _t(sec); x = np.zeros_like(t)
    for k, a, d in ((0.5, 0.6, 3.0), (1, 1, 2.2), (1.19, 0.6, 1.6), (1.56, 0.4, 1.2), (2.0, 0.5, 1.0), (2.74, 0.3, 0.7), (3.76, 0.2, 0.5)):
        x += a * np.sin(2 * np.pi * f0 * k * t + k) * np.exp(-t / d)
    return x * (1 - np.exp(-t / 0.003))

def frame_drum(sec=1.2, f0=72.0, seed=1):
    t = _t(sec); rng = np.random.default_rng(seed)
    f = f0 * (1 + 0.6 * np.exp(-t / 0.04)); ph = 2 * np.pi * np.cumsum(f) / SR
    body = np.sin(ph) * np.exp(-t / 0.35)
    slap = rng.normal(0, 1, len(t)) * np.exp(-t / 0.015)
    return body + 0.3 * _lp(slap, 2500)

def _lp(x, fc):
    a = math.exp(-2 * math.pi * fc / SR); y = np.empty_like(x); s = 0.0
    for i, v in enumerate(x): s = (1 - a) * v + a * s; y[i] = s
    return y

def _bandnoise(n, lo, hi, seed):
    rng = np.random.default_rng(seed); X = np.fft.rfft(rng.normal(0, 1, n))
    fr = np.fft.rfftfreq(n, 1 / SR); X[(fr < lo) | (fr > hi)] = 0
    return np.fft.irfft(X, n)

def whoosh(sec=0.9, seed=2):
    n = int(sec * SR); t = _t(sec)
    lo = _bandnoise(n, 200, 1200, seed); hi = _bandnoise(n, 1200, 6000, seed + 1)
    env = np.sin(np.pi * np.clip(t / sec, 0, 1)) ** 2; sweep = np.clip(t / sec, 0, 1)
    return env * ((1 - sweep) * lo + sweep * hi * 0.6)

def boom(sec=2.2, seed=3):
    t = _t(sec); f = 55 * (1 + 1.2 * np.exp(-t / 0.08)); ph = 2 * np.pi * np.cumsum(f) / SR
    rumble = _bandnoise(len(t), 30, 300, seed) * np.exp(-t / 0.6)
    return np.sin(ph) * np.exp(-t / 0.7) + 0.6 * rumble / (np.max(np.abs(rumble)) or 1) + 0.4 * _bandnoise(len(t), 800, 5000, seed + 1) * np.exp(-t / 0.05)

def hum(sec=1.2, f0=110.0):
    t = _t(sec); env = np.clip(t / sec, 0, 1) ** 1.5
    return env * (np.sin(2 * np.pi * f0 * t) + 0.4 * np.sin(2 * np.pi * f0 * 2.01 * t) + 0.2 * np.sin(2 * np.pi * f0 * 3.02 * t)) * (1 + 0.2 * np.sin(2 * np.pi * 7 * t))

def rustle(sec=0.7, seed=4):
    n = int(sec * SR); rng = np.random.default_rng(seed); t = _t(sec)
    grains = (rng.random(n) < 0.004) * rng.normal(0, 1, n)
    return _bandnoise(n, 1500, 9000, seed) * 0.15 * np.sin(np.pi * t / sec) + np.convolve(grains, np.exp(-np.arange(200) / 30), 'same')

def drone(sec=20.0, f0=55.0, seed=5):
    """Low documentary drone bed (the house bgm feel), loops cleanly at its length."""
    t = _t(sec); x = np.zeros_like(t)
    for k, a in ((1, 1), (1.5, 0.5), (2, 0.6), (3, 0.25), (4.02, 0.12)):
        x += a * np.sin(2 * np.pi * f0 * k * t + k) * (1 + 0.15 * np.sin(2 * np.pi * t * k / sec))
    air = _bandnoise(len(t), 300, 2000, seed) * 0.05
    edge = np.minimum(1, np.minimum(t, sec - t) / 0.5)
    return (x + air) * edge

def impact(seed=101):
    t = _t(0.28); rng = np.random.default_rng(seed)
    return np.sin(2 * np.pi * 68 * t) * np.exp(-t * 28) * 0.85 + rng.uniform(-1, 1, len(t)) * np.exp(-t * 90) * 0.55

def tick(seed=303):
    t = _t(0.09); rng = np.random.default_rng(seed)
    return np.sin(2 * np.pi * 2100 * t) * np.exp(-t * 70) * 0.7 + rng.uniform(-1, 1, len(t)) * np.exp(-t * 120) * 0.35

def payoff_chime():
    t = _t(1.35)
    return sum(np.sin(2 * np.pi * fr * t) * np.exp(-t * (2.2 + k * 0.35)) * (0.45 - k * 0.08)
               for k, fr in enumerate((523.25, 659.25, 783.99)))

# comedy
def pop(seed=11):
    t = _t(0.12); f = 900 * np.exp(-t * 18) + 300; ph = 2 * np.pi * np.cumsum(f) / SR
    return np.sin(ph) * np.exp(-t * 40)

def boing(sec=0.7):
    t = _t(sec); f = 180 + 120 * np.sin(2 * np.pi * 9 * t) * np.exp(-t * 4) + 80 * t; ph = 2 * np.pi * np.cumsum(f) / SR
    return np.sin(ph) * np.exp(-t * 4) * (1 - np.exp(-t / 0.004))

def rimshot():
    """Ba-dum-tss: two drum hits and a cymbal."""
    out = np.zeros(int(1.4 * SR))
    for at, f0 in ((0.0, 160), (0.16, 110)):
        _add(out, frame_drum(0.4, f0, 7) * 0.8, at)
    _add(out, _bandnoise(int(1.0 * SR), 5000, 14000, 8) * np.exp(-_t(1.0) / 0.35) * 3, 0.42)
    return out

def _add(out, x, at):
    i = int(at * SR); n = max(0, min(len(x), len(out) - i)); out[i:i + n] += x[:n]

def sad_trombone():
    """Wah-wah-wah-waaah, four falling notes (a comic failure)."""
    out = []
    for f0, d in ((294, 0.35), (277, 0.35), (262, 0.35), (247, 1.1)):
        t = _t(d); vib = 1 + (0.02 * np.sin(2 * np.pi * 6 * t) if d > 0.5 else 0)
        ph = 2 * np.pi * np.cumsum(f0 * vib) / SR
        env = np.minimum(1, t / 0.04) * np.minimum(1, (d - t) / 0.08)
        out.append(sum(np.sin(ph * k) / k for k in range(1, 7)) * env * (1 - 0.5 * np.cos(2 * np.pi * 3 * t)))
    return np.concatenate(out)

def tick_tock(beats=4, gap=0.5):
    out = np.zeros(int(beats * gap * SR) + SR // 4)
    for b in range(beats):
        _add(out, tick(300 + b) * (1 if b % 2 == 0 else 0.6), b * gap)
    return out

# drama, sympathy
def heartbeat(beats=4, bpm=62):
    out = np.zeros(int(beats * 60 / bpm * SR) + SR // 2)
    for b in range(beats):
        for off, g in ((0.0, 1.0), (0.24, 0.65)):
            _add(out, frame_drum(0.35, 48, 20 + b) * g, b * 60 / bpm + off)
    return _lp(out, 400)

def swell(sec=3.0, f0=220.0):
    """Soft rising string-like pad for an emotional beat."""
    t = _t(sec); env = np.sin(np.pi * np.clip(t / sec, 0, 1)) ** 1.5
    return env * sum(np.sin(2 * np.pi * f0 * r * t * (1 + 0.003 * np.sin(2 * np.pi * 5 * t + r))) / (1 + i)
                     for i, r in enumerate((1, 1.25, 1.5, 2)))

def cue_map(cut_starts, duration, files, first_whoosh=False):
    """The house cue rule (lesson L001): sound accents land on picture cuts.
    For each cut t0: whoosh at t0 - 0.2 (not before the first), impact at t0, tick at t0 + 0.3;
    payoff chime on the last cut. files: {'impact': path, 'whoosh': path, 'tick': path, 'payoff': path}
    (leave any out to skip it). Returns [Cue]. For comedy or drama, swap the files, e.g. pop for impact."""
    starts = sorted({round(t, 3) for t in cut_starts if 0 <= t < duration})
    if not starts or starts[0] != 0: starts = [0.0] + starts
    out = []
    for i, t0 in enumerate(starts):
        if files.get('impact'): out.append(Cue(files['impact'], t0, -12, seed=i))
        if files.get('tick'): out.append(Cue(files['tick'], t0 + 0.3, -16, seed=100 + i))
        if files.get('whoosh') and (i > 0 or first_whoosh): out.append(Cue(files['whoosh'], max(0, t0 - 0.2), -14, seed=200 + i))
    if files.get('payoff'): out.append(Cue(files['payoff'], starts[-1], -13, pitch_var=0))
    return sorted(out, key=lambda c: c.at)

def synth_kit(folder):
    """Write the free starter set of sounds into folder and return {name: path}."""
    items = dict(chime=chime(), bell=bell(), drum=frame_drum(), whoosh=whoosh(), boom=boom(),
                 hum=hum(), rustle=rustle(), page_turn=rustle(1.0, 9), drone_bed=drone(),
                 impact=impact(), tick=tick(), payoff_chime=payoff_chime(),
                 pop=pop(), boing=boing(), rimshot=rimshot(), sad_trombone=sad_trombone(), tick_tock=tick_tock(),
                 heartbeat=heartbeat(), swell=swell())
    return {k: write_wav(os.path.join(folder, k + '.wav'), v) for k, v in items.items()}
