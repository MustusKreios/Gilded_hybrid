"""Gilded Hybrid Shorts check: measures a story against the gilded-hybrid-shorts playbook.

Reads the files the kit already writes (lines.json, voice.json, words.json) and, if given, the final mp4.
It measures; it never edits anything.

  python shorts_check.py stories/<name>
  python shorts_check.py stories/<name> --video out/<name>_9x16.mp4 --cuts 0,147,245 --cues 0.8,3.9 \
         --turn 28.2 --ending loop --kit .

--cuts   frame numbers where the scene cuts (the scene's CUTS list), 30 fps unless --fps
--cues   seconds of other visual or sound resets (glint sweeps, prop entrances, stings, whooshes)
--turn   seconds where the twist line starts, to report its position
--ending loop | bridge | button | payoff  (button = the callback line with the closing glow under it;
         payoff = an ironic last line that ends on its last word, no dim)
--kit    folder that holds hybrid/captions.py, to print the first caption chunks exactly as burned

Each line prints PASS, WARN or FAIL. Any FAIL makes the verdict DUMP.
"""
import argparse, json, os, re, subprocess, sys

EMO = re.compile(r'(@[A-Za-z_]+)?[\U0001F000-\U0001FAFF\u2600-\u27BF][\U0001F000-\U0001FAFF\u2600-\u27BF\u200d\ufe0e\ufe0f]*')
rows = []

def mark(ok, warn, label, detail):
    s = 'PASS' if ok else ('WARN' if warn else 'FAIL')
    rows.append(s); print(f'{s:4}  {label}: {detail}')

def mode_of(d):
    return 'MICRO (15-35 s)' if d <= 35.5 else 'STANDARD (36-60 s)' if d <= 60.5 else 'EXTENDED (61-180 s)' if d <= 180 else 'TOO LONG'

def emoji_times(lines, segs):
    """Seconds where each emoji face change lands: the start of the next spoken word in that line."""
    out = []
    for ln, sg in zip(lines, segs):
        ws, k = sg.get('words', []), 0
        for tok in ln['text'].split():
            if EMO.fullmatch(tok) or (EMO.search(tok) and not EMO.sub('', tok)):
                if ws: out.append(ws[min(k, len(ws) - 1)]['s'] if k < len(ws) else ws[-1]['e'])
                continue
            if EMO.sub('', tok): k += 1
    return out

def probe(video):
    j = json.loads(subprocess.run(['ffprobe', '-v', 'error', '-select_streams', 'v:0', '-show_entries',
        'stream=width,height,r_frame_rate:format=duration', '-of', 'json', video], capture_output=True, text=True).stdout)
    st = j['streams'][0]; a, b = st['r_frame_rate'].split('/')
    return st['width'], st['height'], float(a) / float(b), float(j['format']['duration'])

def loud(video):
    e = subprocess.run(['ffmpeg', '-hide_banner', '-nostats', '-i', video, '-af', 'ebur128=peak=true', '-f', 'null', '-'],
                       capture_output=True, text=True).stderr
    i = re.findall(r'I:\s+(-?[\d.]+) LUFS', e); p = re.findall(r'Peak:\s+(-?[\d.]+) dBFS', e)
    return (float(i[-1]) if i else None), (float(p[-1]) if p else None)

def luma(video):
    e = subprocess.run(['ffmpeg', '-hide_banner', '-i', video, '-vf', 'scale=270:480,signalstats,metadata=print:key=lavfi.signalstats.YAVG',
                        '-f', 'null', '-'], capture_output=True, text=True).stderr
    return [float(x) for x in re.findall(r'YAVG=([\d.]+)', e)]

def main():
    ap = argparse.ArgumentParser(); ap.add_argument('story'); ap.add_argument('--video')
    ap.add_argument('--cuts', default=''); ap.add_argument('--cues', default=''); ap.add_argument('--fps', type=float, default=30)
    ap.add_argument('--turn', type=float); ap.add_argument('--ending', choices=['loop', 'bridge', 'button', 'payoff'], default='loop')
    ap.add_argument('--kit'); ap.add_argument('--night', action='store_true', help='luma floor 90 instead of 105')
    a = ap.parse_args()
    L = json.load(open(os.path.join(a.story, 'lines.json'), encoding='utf-8-sig'))
    V = json.load(open(os.path.join(a.story, 'voice.json'), encoding='utf-8-sig'))
    S = json.load(open(os.path.join(a.story, 'words.json'), encoding='utf-8-sig'))['segments']
    words = [w for sg in S for w in sg['words']]
    total, first, last = V['total'], words[0]['s'], words[-1]['e']
    print(f'== {os.path.basename(os.path.normpath(a.story))}: {len(words)} words, {total:.2f} s, {mode_of(total)}, ending {a.ending}\n')

    # -- clock and voice
    mark(15 <= total <= 180, False, 'Length', f'{total:.1f} s, {mode_of(total)}')
    mark(first <= 0.10, first <= 0.20, 'First syllable', f'{first:.2f} s (READY at 0.10 s or less; set "lead": 0.0)')
    wpm = len(words) / max(0.1, last - first) * 60
    mark(170 <= wpm <= 200, 155 <= wpm <= 215, 'Pace', f'{wpm:.0f} WPM first word to last (target 170-200, voice speed {V.get("speed")})')
    fast = [(sg['text'][:40], round(len(sg['words']) / max(0.1, sg['words'][-1]['e'] - sg['words'][0]['s']) * 60))
            for sg in S if len(sg['words']) >= 4]
    fast = [f for f in fast if f[1] > 260]
    mark(not fast, len(fast) <= 2, 'Rushed lines', ', '.join(f'"{t}..." {n} WPM' for t, n in fast) or 'none over 260 WPM')
    sents = [s.strip() for s in re.split(r'(?<=[.!?])\s+', ' '.join(EMO.sub('', l['text']) for l in L['lines'])) if s.strip()]
    lens = [len(s.split()) for s in sents]; avg = sum(lens) / len(lens)
    longest = max(zip(lens, sents))
    mark(avg <= 12 and longest[0] <= 16, avg <= 14, 'Sentence length', f'average {avg:.1f} words; longest {longest[0]}: "{longest[1][:60]}"')
    gaps = [(round(words[i + 1]['s'] - words[i]['e'], 2), words[i + 1]['s']) for i in range(len(words) - 1)]
    late = S[-2]['words'][0]['s'] if len(S) > 1 else total
    long_gaps = [g for g in gaps if g[0] > 0.5]
    mid_gaps = [g for g in gaps if 0.3 < g[0] <= 0.5 and g[1] < (a.turn or late) - 0.1]
    mark(not long_gaps and len(mid_gaps) <= 2, not long_gaps, 'Dead air',
         f'{len(long_gaps)} pauses over 0.5 s, {len(mid_gaps)} of 0.3-0.5 s before the twist (allowed: 2 punch beats)')
    hook3 = [w['w'] for w in words if w['s'] < 3.0]
    mark(len(hook3) >= 7, len(hook3) >= 5, 'Hook by 0:03', f'{len(hook3)} words spoken: "{" ".join(hook3)}"')
    tail = total - last
    mark(tail <= 0.30, tail <= 0.6, 'Tail after last word', f'{tail:.2f} s (READY at 0.30 s or less; set "tail": 0.1 to 0.25)')

    # -- captions: first chunks as burned (mute read)
    try:
        if a.kit: sys.path.insert(0, os.path.abspath(a.kit))
        from hybrid.captions import chunk_words
        ch = chunk_words([dict(w, w=EMO.sub('', w['w'])) for w in words], 3, fs=84, width=1080 - 64 - 162)
        print(f'INFO  First captions: ' + ' | '.join(' '.join(x['w'].upper() for x in c) for c in ch[:3]) +
              '  (the first chunk is the mute hook text: it must show the anomaly on its own)')
    except Exception:
        print('INFO  First captions: pass --kit <folder with hybrid/> to print them')

    # -- resets: cuts, emoji faces, line starts with a cue, extra cues
    cuts = [int(x) / a.fps for x in a.cuts.split(',') if x.strip()]
    cues = [float(x) for x in a.cues.split(',') if x.strip()]
    faces = emoji_times(L['lines'], S)
    marks = sorted(set([0.0] + cuts + cues + [round(t, 2) for t in faces] + [total]))
    holes = [(round(marks[i + 1] - marks[i], 1), round(marks[i], 1)) for i in range(len(marks) - 1)]
    worst = max(holes)
    if cuts or cues or faces:
        mark(worst[0] <= 4.0, worst[0] <= 5.0, 'Reset cadence',
             f'{len(cuts)} cuts, {len(faces)} face changes, {len(cues)} cues; longest stretch {worst[0]} s from {worst[1]} s (READY at 4 s or less)')
        short = [h for h in holes if h[0] < 0.5 and h[1] > 0]
        if len(short) > 3: print(f'INFO  {len(short)} resets under 0.5 s apart: they blur; spread them')
    else:
        print('WARN  Reset cadence: pass --cuts and --cues (no emoji faces found either)'); rows.append('WARN')
    if a.turn is not None:
        p = a.turn / total * 100
        mark(60 <= p <= 78, 45 <= p <= 82, 'Twist position', f'{p:.0f}% (READY 60-78%; the stake jump before it sits at 45-60%)')
    print('INFO  Line starts: ' + ', '.join(f'{sg["s"] / total * 100:.0f}%' for sg in S))

    # -- the finished file
    if a.video:
        w, h, fps, dur = probe(a.video)
        mark((w, h) == (1080, 1920) and abs(fps - 30) < 0.01, False, 'Frame', f'{w}x{h} at {fps:.2f} fps')
        mark(abs(dur - total) <= 0.1, abs(dur - total) <= 0.5, 'Video matches voice', f'{dur:.2f} s vs voice {total:.2f} s')
        i, p = loud(a.video)
        mark(i is not None and abs(i + 14) <= 1 and p <= -1.0, False, 'Loudness', f'{i} LUFS, true peak {p} dB (target -14, at most -1)')
        y = luma(a.video); floor = 90 if a.night else 105
        if y:
            n_dim = max(1, int(0.9 * fps)) if a.ending == 'button' else 0
            body = y[:len(y) - n_dim] if n_dim else y
            mark(y[0] >= 60, False, 'Frame 1 lit', f'luma {y[0]:.0f} (no black or fade-in first frame)')
            mark(min(body) >= floor, min(body) >= floor - 8, 'Brightness', f'lowest {min(body):.0f}, mean {sum(body) / len(body):.0f} (floor {floor})')
            if a.ending == 'loop':
                mark(abs(y[-1] - y[0]) <= 12, abs(y[-1] - y[0]) <= 25, 'Loop seam light', f'last frame {y[-1]:.0f} vs first {y[0]:.0f} (no dim before a loop)')

    bad = rows.count('FAIL'); warn = rows.count('WARN')
    print(f'\nVERDICT: {"DUMP" if bad else "READY"}  ({bad} fail, {warn} warn). Judge by eye too: the mute test, faces readable, safe zones, the seam.')

if __name__ == '__main__':
    main()
