"""Shot plan -> frames: turns a story's shots.json into the exact frames and seconds the scene, the sound and
the checker need, timed by the real voice (words.json). Run it right after the voice step.

  python shot_plan.py stories/<name>            # writes stories/<name>/plan_frames.json and prints the checker command

shots.json (written by the script writer, one entry per planned reset; "line" is 0-based):
  {"set": "bakery", "plan": [
     {"line": 0, "do": "cut",   "shot": "medium", "what": "Mateo behind the counter, the key on it, push in"},
     {"line": 3, "do": "punch", "at": "sweats",  "what": "fov down 5 on the dealer"},
     {"line": 4, "do": "glint", "at": "five"},
     {"line": 5, "do": "sfx",   "name": "boom", "at": "fifty"},
     {"line": 6, "do": "enter", "what": "the velvet suit slides in"}, ...]}
  do:   cut | punch | crane | glint | glow | enter | sfx
  at:   a word of that line (first match) or a word index; default the line's first word
  shot: wide | medium | close (cuts only); a cut lands 3 frames before its word, as the playbook asks
  sfx:  name from hybrid/sound.py (whoosh, take_sting, shimmer, pluck, boom, coin_drop, tick, crinkle)

plan_frames.json: {"fps", "total", "frames", "shots": [{"start", "line", "shot", "what"}], "cuts": [...],
  "events": [{"do", "line", "t", "frame", "what"|"name"}], "cues": [seconds], "turn": s, "stake": s,
  "faces": [{"t", "who", "face"}], "check": "<shorts_check command>"}
"""
import json, math, os, re, sys

EMO = re.compile(r'(?:@(?P<who>[A-Za-z_][\w-]*))?(?P<e>[\U0001F000-\U0001FAFF\u2600-\u27BF][\U0001F000-\U0001FAFF\u2600-\u27BF\u200d\ufe0e\ufe0f]*)')
FULL_RESET = ('cut', 'punch', 'crane', 'glint', 'glow', 'enter')

def norm(w): return re.sub(r"[^a-z0-9']", '', w.lower())

def main(story, fps=30, lead=3):
    L = json.load(open(os.path.join(story, 'lines.json'), encoding='utf-8-sig'))
    V = json.load(open(os.path.join(story, 'voice.json'), encoding='utf-8-sig'))
    S = json.load(open(os.path.join(story, 'words.json'), encoding='utf-8-sig'))['segments']
    P = json.load(open(os.path.join(story, 'shots.json'), encoding='utf-8-sig'))
    total = V['total']; N = int(math.ceil(total * fps))
    def when(e):
        ws = S[e['line']]['words']; k = e.get('at')
        if isinstance(k, str):
            hit = [i for i, w in enumerate(ws) if norm(w['w']) == norm(k)]
            if not hit: print(f'WARN  "{k}" not found in line {e["line"] + 1}; using its first word'); k = 0
            else: k = hit[0]
        return ws[min(k or 0, len(ws) - 1)]['s'] if ws else S[e['line']]['s']
    shots, events = [], []
    for e in P['plan']:
        t = when(e)
        if e['do'] == 'cut':
            fr = 0 if not shots else max(0, int(round(t * fps)) - lead)
            shots.append(dict(start=fr, line=e['line'], shot=e.get('shot', 'medium'), what=e.get('what', '')))
        else:
            events.append(dict(do=e['do'], line=e['line'], t=round(t, 3), frame=int(round(t * fps)),
                               **{k: e[k] for k in ('what', 'name') if k in e}))
    shots.sort(key=lambda s: s['start'])
    if not shots or shots[0]['start'] != 0: print('FAIL  the plan needs a cut on line 0 (the opening shot)')
    cuts = [s['start'] for s in shots[1:]]
    beats = [l.get('beat', '') for l in L['lines']]
    seg_at = lambda b: next((round(S[i]['s'], 3) for i, x in enumerate(beats) if x == b), None)
    sys.path[:0] = [p for p in (os.environ.get('GCC_KIT'),) if p]
    try:
        from gcc.emoji import face_beats
        faces = [dict(t=round(t, 3), who=w, face=f) for t, w, f in face_beats(L, {'segments': S})]
    except Exception:
        faces = []; print('INFO  set GCC_KIT to the kit engine folder to list the emoji face beats')
    cues = sorted({e['t'] for e in events if e['do'] in FULL_RESET})
    out = dict(fps=fps, total=total, frames=N, shots=shots, cuts=cuts, events=events, cues=cues,
               turn=seg_at('twist'), stake=seg_at('stake'), faces=faces, ending=L.get('ending', 'loop'))
    name = os.path.basename(os.path.normpath(story))
    out['check'] = (f'python <gilded-hybrid-shorts>/scripts/shorts_check.py {story} --kit <kit> --cuts {",".join(map(str, cuts))} '
                    f'--cues {",".join(f"{c:.2f}" for c in cues)} --turn {out["turn"]} --ending {out["ending"]} --video out/{name}_9x16.mp4')
    json.dump(out, open(os.path.join(story, 'plan_frames.json'), 'w', encoding='utf-8'), indent=1, ensure_ascii=False)

    # report: shot lengths, the longest stretch with no reset, faces on wide shots
    ends = [s['start'] for s in shots[1:]] + [N]
    print(f'{len(shots)} shots over {total:.2f} s ({N} frames)')
    for s, b in zip(shots, ends):
        flag = '  <- over 4 s: add a punch-in or a cut' if (b - s['start']) / fps > 4.0 and not any(
            s['start'] < e['frame'] < b for e in events if e['do'] in FULL_RESET) else ''
        print(f'  f{s["start"]:5d}  {(b - s["start"]) / fps:4.1f} s  line {s["line"] + 1:2d}  {s["shot"]:6s} {s["what"][:60]}{flag}')
    marks = sorted(set([0.0, total] + [c / fps for c in cuts] + cues + [f['t'] for f in faces]))
    worst = max((round(b - a, 2), round(a, 2)) for a, b in zip(marks, marks[1:]))
    print(f'longest stretch with no reset: {worst[0]} s from {worst[1]} s (READY at 4 s or less)')
    for f in faces:
        sh = [s for s, b in zip(shots, ends) if s['start'] <= f['t'] * fps < b]
        if sh and sh[0]['shot'] == 'wide': print(f'WARN  face {f["face"]} for {f["who"]} at {f["t"]} s lands on a wide shot: it will not read')
    print('wrote', os.path.join(story, 'plan_frames.json'))
    print('checker:', out['check'])

if __name__ == '__main__':
    if len(sys.argv) != 2 or sys.argv[1].startswith('-'):
        print(__doc__.strip().split('\n\n')[1]); sys.exit(2)
    main(sys.argv[1])
