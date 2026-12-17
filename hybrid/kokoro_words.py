"""Word timings for Kokoro TTS narration, straight from the model (no speech-to-text needed).

Kokoro reports how long it speaks each phoneme. This groups the phonemes into words and places them on
the film's timeline, so the word captions and the talking mouths follow the real voice.

hybrid.voice_kokoro writes words.json together with the voice. To redo only the word timings for a voice.json
whose lines were made with the same voice, speed and trim (hybrid.voice_kokoro.trim_bounds):

  python -m hybrid.kokoro_words stories/<story>/voice.json stories/<story>/words.json The output has the same shape
as a faster-whisper transcript: {"segments": [{"s", "e", "text", "words": [{"w", "s", "e"}]}]}.
"""
import json, re, sys
import numpy as np


def _ph_len(ph):
    return len(re.sub(r"[ˈˌː,.!?;:'\"\s-]", '', ph))

def line_words(K, text, voice, speed, lang='en-us', start=0.0):
    """[(word, start_s, end_s)] for one line whose trimmed audio begins at `start` on the timeline."""
    from .voice_kokoro import trim_bounds
    audio, sr, timing = K.create_timed(text, voice=voice, speed=speed, lang=lang)
    i0, _ = trim_bounds(audio, sr); off = start - i0 / sr
    groups, cur = [], []
    for t in timing:
        if t.phoneme == ' ':
            if cur: groups.append(cur); cur = []
        else: cur.append(t)
    if cur: groups.append(cur)
    groups = [g for g in groups if any(re.search(r'\w', p.phoneme) for p in g)]
    words = text.split()
    wl = [max(1, _ph_len(K.tokenizer.phonemize(re.sub(r"[^\w']", '', w) or w, lang))) for w in words]
    out, wi = [], 0
    for gi, g in enumerate(groups):
        s, e = g[0].start + off, g[-1].end + off
        need = _ph_len(''.join(p.phoneme for p in g))
        take = [wi]; got = wl[wi]; wi += 1
        left_groups = len(groups) - gi - 1
        while wi < len(words) and len(words) - wi > left_groups and got < 0.8 * need:   # espeak joined words ("that one")
            take.append(wi); got += wl[wi]; wi += 1
        if gi == len(groups) - 1: take += list(range(wi, len(words))); wi = len(words)
        tot = sum(wl[k] for k in take); t = s
        for k in take:
            d = (e - s) * wl[k] / tot; out.append((words[k], round(t, 3), round(t + d, 3))); t += d
    return out

def main(voice_json, out_json):
    from .voice_kokoro import load
    V = json.load(open(voice_json)); K = load()
    segs = []
    for l in V['lines']:
        ws = line_words(K, l['text'], V.get('voice', 'af_heart'), V.get('speed', 1.0), V.get('lang', 'en-us'), l['start'])
        segs.append(dict(s=l['start'], e=l['end'], text=l['text'], who=l.get('who', 'narr'),
                         words=[dict(w=w, s=s, e=e) for w, s, e in ws]))
    json.dump(dict(segments=segs), open(out_json, 'w'), indent=1)
    print(sum(len(s['words']) for s in segs), 'words ->', out_json)

if __name__ == '__main__':
    main(sys.argv[1], sys.argv[2])
