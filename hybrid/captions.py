"""Gilded Hybrid word captions: big bold words, 3 at a time, the spoken word in Gilded gold.

Adapted from the roblox-town-shorts "viral" captions: Inter Black (bundled in fonts/inter, a close
free stand-in for Arial Black), uppercase, white with a thick dark outline and a soft shadow, the active
word gold and about 12% bigger, each chunk pops in. Baseline at 72% of the frame height, inside the
9:16 safe area (clear of the top 10%, bottom 20% and right 15%); a chunk that would not fit on one
line is cut shorter, so captions never wrap.

  python -m hybrid.captions VIDEO WORDS_JSON OUT.mp4 [--words 3] [--pos 0.72] [--color FFD349] [--size 1.0]
  python -m hybrid.captions VIDEO WORDS_JSON OUT.mp4 --audio MIX.wav   # also put the master mix on (final step)
  python -m hybrid.captions VIDEO WORDS_JSON OUT.mp4 --ass-only        # write OUT.ass, burn nothing

WORDS_JSON: {"segments": [{"words": [{"w", "s", "e"}]}]}, from hybrid.kokoro_words (Kokoro) or faster-whisper.
Without --audio the video's own sound is copied as it is.
"""
import argparse, json, os, subprocess

PACK = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FONTS = os.path.join(PACK, 'fonts', 'inter')
GOLD = 'FFD349'          # the Gilded palette's bright gold
INK = '1A1008'           # outline: the palette's dark umber, near black
FONT = 'Inter Black'

def _no_emoji(t):
    import re
    return re.sub(r'@?[A-Za-z_]*[\U0001F000-\U0001FAFF\u2600-\u27BF][\U0001F000-\U0001FAFF\u2600-\u27BF\u200d\ufe0e\ufe0f]*', '', t).strip()

def _col(hexrgb, alpha='00'):
    r, g, b = hexrgb[0:2], hexrgb[2:4], hexrgb[4:6]
    return f'&H{alpha}{b}{g}{r}'.upper()

def _ts(t):
    h, r = divmod(max(0.0, t), 3600); m, s = divmod(r, 60)
    return f'{int(h)}:{int(m):02d}:{s:05.2f}'

def text_width(text, fs):
    """Width in pixels of `text` as libass draws it at font size fs (libass sizes by line height, about 0.87 of PIL's)."""
    try:
        from PIL import ImageFont
        f = ImageFont.truetype(os.path.join(FONTS, 'Inter-Black.otf'), fs)
        return f.getlength(text) * 0.87 + 2 * len(text)
    except Exception:
        return 0.56 * fs * len(text)

def chunk_words(words, most=3, gap=0.45, fs=84, width=None):
    """Groups of up to `most` words that each fit on one line of `width` pixels (the spoken word drawn 12% bigger).
    Phrases end at . ? ! , ; : and at pauses longer than `gap` seconds; each phrase is cut into as few chunks
    as fit, as even as possible, so no word is left hanging on its own."""
    def fits(ws):
        if width is None: return True
        t = ' '.join(x['w'].upper() for x in ws)
        return text_width(t, fs) + 0.12 * max(text_width(x['w'].upper(), fs) for x in ws) <= width
    phrases, cur = [], []
    for w in words:
        if cur and (w['s'] - cur[-1]['e'] > gap or cur[-1]['w'][-1:] in '.?!,;:'):
            phrases.append(cur); cur = []
        cur.append(w)
    if cur: phrases.append(cur)
    chunks = []
    for ph in phrases:
        n = len(ph); best = {0: (0, 0, [])}          # end index -> (chunks, squares, cut points)
        for e in range(1, n + 1):
            opts = []
            for b in range(max(0, e - most), e):
                if b in best and (e - b == 1 or fits(ph[b:e])):
                    c, q, cuts = best[b]; opts.append((c + 1, q + (e - b) ** 2, cuts + [e]))
            if opts: best[e] = min(opts, key=lambda o: (o[0], o[1]))    # fewest chunks, then the most even
        b = 0
        for e in best[n][2]: chunks.append(ph[b:e]); b = e
    return chunks

def build_ass(words, W=1080, H=1920, most=3, pos=0.72, color=GOLD, size=1.0, hold_last=1.0):
    fs = int(min(W, H) * 0.078 * size)
    hi = _col(color)
    left, right = int(W * 0.06), int(W * 0.15)         # the right 15% sits under the platforms' buttons
    chunks = chunk_words(words, most, fs=fs, width=W - left - right)
    lines = []
    for ci, ch in enumerate(chunks):
        nxt = chunks[ci + 1][0]['s'] if ci + 1 < len(chunks) else ch[-1]['e'] + hold_last
        end_chunk = min(ch[-1]['e'] + 0.25, nxt) if ci + 1 < len(chunks) else nxt
        toks = [w['w'].upper() for w in ch]
        for j, w in enumerate(ch):
            st = ch[0]['s'] if j == 0 else w['s']
            en = ch[j + 1]['s'] if j + 1 < len(ch) else end_chunk
            if en <= st: continue
            parts = ['{\\c' + hi + '&\\fscx112\\fscy112}' + tk + '{\\r}' if k == j else tk for k, tk in enumerate(toks)]
            pop = '{\\fscx80\\fscy80\\t(0,90,\\fscx100\\fscy100)}' if j == 0 else ''
            lines.append(f"Dialogue: 0,{_ts(st)},{_ts(en)},Cap,,0,0,0,,{pop}{' '.join(parts)}")
    ol = max(2, int(fs * 0.09))
    head = f"""[Script Info]
ScriptType: v4.00+
PlayResX: {W}
PlayResY: {H}
WrapStyle: 0
ScaledBorderAndShadow: yes

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Cap,{FONT},{fs},&H00FFFFFF,&H00FFFFFF,{_col(INK)},&H96000000,0,0,0,0,100,100,2,0,1,{ol},3,2,{left},{right},{int(H * (1 - pos))},1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""
    return head + '\n'.join(lines) + '\n', len(chunks)

def _filter_path(path, cwd):
    """A path FFmpeg's filter syntax accepts on Windows too: relative with / where it can, else C\\:/... escaped."""
    try: p = os.path.relpath(path, cwd)
    except ValueError: p = os.path.abspath(path)
    p = p.replace('\\', '/')
    return "'" + p.replace(':', '\\:') + "'"

def loudness(path):
    """(integrated LUFS, true peak dB) of a file's sound, measured with ffmpeg ebur128."""
    err = subprocess.run(['ffmpeg', '-hide_banner', '-nostats', '-i', path, '-af', 'ebur128=peak=true', '-f', 'null', '-'],
                         capture_output=True, text=True).stderr
    tail = err[err.rindex('Summary'):]
    i = float(tail.split('I:')[1].split()[0]); peak = float(tail.split('Peak:')[1].split()[0])
    return i, peak

def burn(video, words_json, out, most=3, pos=0.72, color=GOLD, size=1.0, ass_only=False, audio=None):
    """Burn the captions onto `video`. With `audio` (the master mix), also put that sound on, as AAC 256k,
    and check its true peak after encoding (AAC can push a transient over the mix's own peak)."""
    info = json.loads(subprocess.run(['ffprobe', '-v', 'error', '-select_streams', 'v:0', '-show_entries', 'stream=width,height',
                                      '-of', 'json', video], capture_output=True, text=True, check=True).stdout)['streams'][0]
    words = [w for s in json.load(open(words_json, encoding='utf-8'))['segments'] for w in s.get('words', []) if w['w']]
    for w in words: w['w'] = _no_emoji(w['w'])             # emoji faces never show in captions
    words = [w for w in words if w['w']]
    ass, n = build_ass(words, info['width'], info['height'], most, pos, color, size)
    os.makedirs(os.path.dirname(os.path.abspath(out)), exist_ok=True)
    assp = os.path.splitext(os.path.abspath(out))[0] + '.ass'
    open(assp, 'w', encoding='utf-8').write(ass)
    print(f'{n} caption chunks -> {assp}')
    if ass_only: return assp
    outdir = os.path.dirname(assp)
    vf = f"subtitles={_filter_path(assp, outdir)}:fontsdir={_filter_path(FONTS, outdir)}"
    cmd = ['ffmpeg', '-v', 'error', '-y', '-i', os.path.abspath(video)]
    if audio:
        cmd += ['-i', os.path.abspath(audio), '-map', '0:v', '-map', '1:a', '-c:a', 'aac', '-b:a', '256k', '-ar', '48000']
    else:
        cmd += ['-c:a', 'copy']
    cmd += ['-vf', vf, '-c:v', 'libx264', '-crf', '18', '-preset', 'medium', '-pix_fmt', 'yuv420p',
            '-movflags', '+faststart', os.path.abspath(out)]
    subprocess.run(cmd, cwd=outdir, check=True)
    if audio:
        lufs, tp = loudness(out)
        gain = 0.0
        for _ in range(4):   # trim the encoded sound just enough to keep the true peak at or under -1 dB
            if tp <= -1.0: break
            gain += -1.15 - tp
            fixed = os.path.abspath(out) + '.tmp.mp4'
            subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', os.path.abspath(out), '-i', os.path.abspath(audio),
                            '-map', '0:v', '-map', '1:a', '-c:v', 'copy', '-af', f'volume={gain:.2f}dB',
                            '-c:a', 'aac', '-b:a', '256k', '-ar', '48000', '-movflags', '+faststart', fixed], check=True)
            os.replace(fixed, os.path.abspath(out)); lufs, tp = loudness(out)
        print(f'sound: {lufs:.1f} LUFS, true peak {tp:.1f} dB')
    print('captioned ->', out)
    return out

if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('video'); ap.add_argument('words'); ap.add_argument('out')
    ap.add_argument('--words', dest='most', type=int, default=3); ap.add_argument('--pos', type=float, default=0.72)
    ap.add_argument('--color', default=GOLD); ap.add_argument('--size', type=float, default=1.0)
    ap.add_argument('--ass-only', action='store_true'); ap.add_argument('--audio', default=None, help='master mix to put on')
    a = ap.parse_args()
    burn(a.video, a.words, a.out, a.most, a.pos, a.color, a.size, a.ass_only, a.audio)
