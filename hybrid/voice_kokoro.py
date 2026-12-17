"""Narration with Kokoro TTS (free, runs on your own computer, no account): voice.wav, voice.json and words.json.

  python -m hybrid.voice_kokoro stories/<story>

Reads stories/<story>/lines.json:
  {"voice": "af_heart", "speed": 1.12, "lang": "en-us", "lead": 0.15,
   "lines": [{"who": "narr", "text": "...", "gap": 0.0}, {"who": "nena", "text": "...", "gap": 0.15}, ...]}
  who:  "narr" for the narrator, or a character's name when a character says the line on screen
        (the scene gives that character's mouth the line's audio).
  gap:  seconds of silence before the line (keep pauses under about 0.5 s; see the skill's narration rules).
  text may carry emoji faces ("At first, 😂 she laughed."): they are taken out before Kokoro speaks and never
        reach the captions; gcc.emoji.emoji_tracks turns them into face changes on the words (see gcc/emoji.py).
        Optional "face": whose face this line's emojis set (default: the speaker, or lines.json's top "face").

Writes, in the same folder:
  voice.wav    all lines on one timeline (24 kHz mono)
  voice.json   {"sr", "total", "voice", "speed", "lang", "lines": [{"who", "text", "start", "end"}]}
  words.json   every word's start and end, for the gold word captions (hybrid.captions)

Kokoro speaks English (and a few other languages); it has no Tagalog voice. Voices: af_heart, af_bella,
am_michael, bf_emma, bm_george and more (see the kokoro-onnx voices list).

Model files (about 330 MB, once): put kokoro-v1.0.onnx and voices-v1.0.bin in models/kokoro/ at the top of
the kit, or point KOKORO_DIR at the folder that has them. The README says where to download them.
"""
import json, os, sys
import numpy as np

KIT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
for _p in (os.environ.get('GCC_KIT'), os.path.join(KIT, 'engine')):
    if _p and os.path.isdir(_p) and _p not in sys.path: sys.path.insert(0, _p)
try:
    from gcc.emoji import clean_text     # noqa: E402  emoji faces out of the spoken text
except ImportError:                      # an older engine without the emoji map: just take emojis out
    import re as _re
    def clean_text(t):
        t = _re.sub(r'@?[A-Za-z_]*[\U0001F000-\U0001FAFF\u2600-\u27BF][\U0001F000-\U0001FAFF\u2600-\u27BF\u200d\ufe0e\ufe0f]*', '', t)
        return _re.sub(r'\s+([,.!?;:])', r'\1', _re.sub(r'\s+', ' ', t)).strip()

def model_dir():
    d = os.environ.get('KOKORO_DIR') or os.path.join(KIT, 'models', 'kokoro')
    for f in ('kokoro-v1.0.onnx', 'voices-v1.0.bin'):
        if not os.path.exists(os.path.join(d, f)):
            raise SystemExit(f'Kokoro model file missing: {os.path.join(d, f)}\n'
                             'Download kokoro-v1.0.onnx and voices-v1.0.bin (README, "Kokoro voice") into models/kokoro/.')
    return d

def load():
    from kokoro_onnx import Kokoro
    d = model_dir()
    return Kokoro(os.path.join(d, 'kokoro-v1.0.onnx'), os.path.join(d, 'voices-v1.0.bin'))

def trim_bounds(audio, sr, gate=0.01, pre=0.02, post=0.06):
    """Silence off both ends of a line (the word timings use the same rule)."""
    nz = np.where(np.abs(audio) > gate)[0]
    return max(0, nz[0] - int(pre * sr)), nz[-1] + int(post * sr)

def make(story_dir, K=None):
    import soundfile as sf
    from .kokoro_words import line_words
    cfg = json.load(open(os.path.join(story_dir, 'lines.json'), encoding='utf-8'))
    voice, speed, lang = cfg.get('voice', 'af_heart'), cfg.get('speed', 1.0), cfg.get('lang', 'en-us')
    K = K or load()
    t, parts, meta, segs, sr0 = cfg.get('lead', 0.15), [], [], [], 24000
    for ln in cfg['lines']:
        text = clean_text(ln['text'])          # emoji faces out: Kokoro never reads them, captions never show them
        audio, sr = K.create(text, voice=voice, speed=speed, lang=lang); sr0 = sr
        i0, i1 = trim_bounds(audio, sr); audio = audio[i0:i1]
        t += ln.get('gap', 0.3)
        start, end = round(t, 3), round(t + len(audio) / sr, 3)
        meta.append(dict(who=ln.get('who', 'narr'), text=text, start=start, end=end))
        if text != ln['text']: meta[-1]['tagged'] = ln['text']
        ws = line_words(K, text, voice, speed, lang, start)
        segs.append(dict(s=start, e=end, text=text, who=ln.get('who', 'narr'), words=[dict(w=w, s=a, e=b) for w, a, b in ws]))
        parts.append((t, audio)); t += len(audio) / sr
        print(f'{start:6.2f}-{end:6.2f}  {ln["text"]}', flush=True)
    total = t + cfg.get('tail', 0.4)
    buf = np.zeros(int(total * sr0), np.float32)
    for t0, a in parts:
        i = int(t0 * sr0); buf[i:i + len(a)] += a
    sf.write(os.path.join(story_dir, 'voice.wav'), buf, sr0)
    json.dump(dict(sr=sr0, total=round(total, 3), voice=voice, speed=speed, lang=lang, lines=meta),
              open(os.path.join(story_dir, 'voice.json'), 'w'), indent=1)
    json.dump(dict(segments=segs), open(os.path.join(story_dir, 'words.json'), 'w'), indent=1)
    print(f'voice {total:.2f} s, {sum(len(s["words"]) for s in segs)} words -> {story_dir}')

if __name__ == '__main__':
    make(sys.argv[1])
