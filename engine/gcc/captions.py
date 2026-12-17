"""Gilded Cosmos Cutout: narration -> scroll caption timing (story-agnostic).

draw_scroll() needs lines = [(start_frame, end_frame, text)]. Build them from:
  lines_from_clips(texts, clip_paths)        one audio file per line (typical TTS output)
  lines_from_audio(texts, narration_path)    one long narration file; lines placed on its speech
  lines_from_rate(texts, start, wpm=150)     no audio yet (animatic timing)
Then fit_to_scroll() splits any line too wide for the banderole, and to_srt() writes subtitles.
"""
import math, re
import numpy as np
from . import core
from .lipsync import load_audio

def duration_s(path):
    s, sr = load_audio(path); return len(s) / sr

def lines_from_clips(texts, clips, start_frame=8, gap_s=0.35, fps=None, tail=6):
    """Back-to-back clips: each caption starts with its clip and ends `tail` frames after it.
    Returns (lines, clip_starts) where clip_starts are the frames to place each audio clip."""
    fps = fps or core.FPS; f = start_frame; lines, starts = [], []
    for t, c in zip(texts, clips):
        d = int(round(duration_s(c) * fps)); starts.append(f)
        lines.append((f, f + d + tail, t)); f += d + int(round(gap_s * fps)) + tail
    return lines, starts

def speech_segments(samples, sr, fps=None, thresh=0.06, min_gap_s=0.22, min_len_s=0.12):
    """Frames where someone is speaking: [(start, end), ...]."""
    fps = fps or core.FPS; hop = sr / fps; n = int(len(samples) / hop)
    rms = np.array([np.sqrt(np.mean(samples[int(i * hop):int((i + 1) * hop)].astype(np.float64) ** 2) + 1e-12) for i in range(n)])
    ref = np.percentile(rms, 95) if n else 1
    on = rms > thresh * ref
    segs, i = [], 0
    while i < n:
        if on[i]:
            j = i
            while j < n and on[j]: j += 1
            segs.append([i, j]); i = j
        else: i += 1
    merged = []
    for s in segs:
        if merged and s[0] - merged[-1][1] < min_gap_s * fps: merged[-1][1] = s[1]
        else: merged.append(s)
    return [tuple(s) for s in merged if s[1] - s[0] >= min_len_s * fps]

def lines_from_audio(texts, path, offset_frame=0, fps=None, tail=6):
    """Place each line on one narration file: speech time is shared out by text length,
    and every boundary snaps to the nearest pause."""
    fps = fps or core.FPS
    s, sr = load_audio(path); segs = speech_segments(s, sr, fps)
    if not segs: return lines_from_rate(texts, offset_frame)
    total = sum(b - a for a, b in segs); w = [max(1, len(t)) for t in texts]; W_ = sum(w)
    gaps = [segs[i][1] for i in range(len(segs) - 1)]   # candidate boundaries (end of a segment)
    def speech_to_frame(x):   # x frames of speech elapsed -> timeline frame
        for a, b in segs:
            if x <= b - a: return a + x
            x -= b - a
        return segs[-1][1]
    bounds, acc = [segs[0][0]], 0
    for wi in w[:-1]:
        acc += wi; f = speech_to_frame(total * acc / W_)
        if gaps: f = min(gaps, key=lambda g: abs(g - f))
        bounds.append(max(f, bounds[-1] + 1))
    bounds.append(segs[-1][1])
    return [(offset_frame + bounds[i], offset_frame + bounds[i + 1] + tail, t) for i, t in enumerate(texts)]

def lines_from_rate(texts, start_frame=8, wpm=150, gap_frames=10, min_frames=45, fps=None):
    fps = fps or core.FPS; f = start_frame; out = []
    for t in texts:
        d = max(min_frames, int(len(t.split()) / wpm * 60 * fps) + 12)
        out.append((f, f + d, t)); f += d + gap_frames
    return out

def fit_to_scroll(lines, max_w=None, font=core.FELL, size=46):
    """Split lines wider than the scroll into word-wrapped pieces, sharing the time by length."""
    import cairo
    max_w = max_w or (min(1360, core.W - 160) - 140)
    surf = cairo.ImageSurface(cairo.FORMAT_A8, 8, 8); ctx = cairo.Context(surf)
    ctx.select_font_face(font); ctx.set_font_size(size)
    width = lambda s: ctx.text_extents(s).x_advance
    out = []
    for a, b, text in lines:
        if width(text) <= max_w: out.append((a, b, text)); continue
        words, parts, cur = text.split(), [], ''
        for wd in words:
            nxt = (cur + ' ' + wd).strip()
            if width(nxt) > max_w and cur: parts.append(cur); cur = wd
            else: cur = nxt
        if cur: parts.append(cur)
        tot = sum(len(p) for p in parts); t = a
        for i, p in enumerate(parts):
            e = b if i == len(parts) - 1 else int(t + (b - a) * len(p) / tot)
            out.append((int(t), e, p)); t = e + 1
    return out

def to_srt(lines, path, fps=None):
    fps = fps or core.FPS
    def ts(f):
        s = f / fps; h, m = int(s // 3600), int(s % 3600 // 60); return f'{h:02d}:{m:02d}:{s % 60:06.3f}'.replace('.', ',')
    with open(path, 'w', encoding='utf-8') as fh:
        for i, (a, b, t) in enumerate(lines, 1):
            fh.write(f'{i}\n{ts(a)} --> {ts(b)}\n{t}\n\n')
    return path

# ---------------------------------------------------------------- word timings (alignment.json)
def load_words(src):
    """Word timings in the house alignment.json shape: {'words': [{'word', 'start', 'end'}]} (seconds).
    src: a path, a dict, or a list of words. Works for any TTS or forced aligner that gives word times
    (ElevenLabs timestamps, WhisperX, Kokoro's spread estimate, or your own hand-timed list)."""
    import json
    if isinstance(src, str): src = json.load(open(src, encoding='utf-8'))
    if isinstance(src, dict): src = src.get('words', [])
    return [dict(word=w['word'], start=float(w['start']), end=float(w['end'])) for w in src]

_BREAK = re.compile(r"[.!?…]['\"”’)]*$|[,;:—–]$")

def lines_from_words(words, fps=None, max_chars=42, min_s=1.0, tail_s=0.2, offset_s=0.0):
    """Group word timings into scroll lines: break after sentence ends, after commas once a line is half full,
    and before max_chars. Tagalog and Taglish work the same (no word lists, punctuation only).
    Returns [(start_frame, end_frame, text)]."""
    fps = fps or core.FPS; words = load_words(words)
    out, cur = [], []
    def flush(n=None):
        if not cur: return
        part = cur[:n] if n else list(cur)
        a = part[0]['start'] + offset_s; b = max(part[-1]['end'] + offset_s + tail_s, a + min_s)
        out.append([int(round(a * fps)), int(round(b * fps)), ' '.join(w['word'] for w in part)])
        del cur[:len(part)]
    for w in words:
        text = ' '.join(x['word'] for x in cur + [w])
        ends = re.search(r"[.!?…]['\"”’)]*$", w['word'])
        if cur and len(text) > max_chars and not (ends and len(text) <= max_chars + 8):
            commas = [i for i, x in enumerate(cur) if re.search(r"[,;:—–]$", x['word']) and i >= 1]
            flush(commas[-1] + 1 if commas else None)
        cur.append(w)
        n = len(' '.join(x['word'] for x in cur))
        if re.search(r"[.!?…]['\"”’)]*$", w['word']) or (re.search(r"[,;:—–]$", w['word']) and n > max_chars * 0.5): flush()
    flush()
    for i in range(len(out) - 1):           # no overlaps: a line ends before the next starts
        out[i][1] = min(out[i][1], out[i + 1][0] - 1)
    return [tuple(l) for l in out]

def mouth_from_words(words, fps=None, offset_s=0.0):
    """A MouthTrack built from word timings (no audio analysis): each word gets its own syllable pulses,
    and the mouth closes in the gaps between words. Good when the TTS gives timings but you want
    shapes that follow the text exactly."""
    from .lipsync import MouthTrack, text_frames
    fps = fps or core.FPS; words = load_words(words)
    if not words: return MouthTrack([], 0)
    f0 = int(round((words[0]['start'] + offset_s) * fps)); f1 = int(round((words[-1]['end'] + offset_s) * fps))
    vals = [dict(mouth=0.0, mouth_w=1.0) for _ in range(max(1, f1 - f0 + 1))]
    for w in words:
        a = int(round((w['start'] + offset_s) * fps)) - f0; b = int(round((w['end'] + offset_s) * fps)) - f0
        for i, v in enumerate(text_frames(w['word'], max(1, b - a))):
            if 0 <= a + i < len(vals): vals[a + i] = v
    return MouthTrack(vals, f0)

def spread_words(text, duration_s, start_s=0.0):
    """Rough word timings when the voice tool gives none: time shared by letter count (the house fallback).
    Better: a forced aligner, or the voice tool's own timestamps."""
    toks = text.split(); wts = [max(1, len(re.sub(r"[^\w']", '', t))) for t in toks]; tot = sum(wts) or 1
    t, out = start_s, []
    for tok, w in zip(toks, wts):
        d = duration_s * w / tot; out.append(dict(word=tok, start=round(t, 3), end=round(t + d, 3))); t += d
    return out
