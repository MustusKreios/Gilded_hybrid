"""Script lint for the Gilded Hybrid script writer: grades a lines.json against the gilded-hybrid-shorts playbook
BEFORE any voice is made, from word counts and an estimated Kokoro clock. It measures; it never edits.

  python script_lint.py stories/<name>                       # lines.json (+ shots.json if present)
  python script_lint.py stories/<name> --ending loop --kit <kit folder with engine/gcc and hybrid/>

lines.json is the kit's normal file, with two optional keys the voice step ignores:
  top level  "mode":   "micro" | "standard" | "extended"   (else picked from the estimated length)
             "ending": "loop" | "bridge" | "button" | "payoff" (else --ending, default loop)
  each line  "beat":   hook | context | doubter | escalation | stake | echo | question | twist | reveal | explain |
                       rehook | ending   (one per line; see the skill's beat sheet)

After the voice exists, grade the real clock with the playbook's shorts_check.py instead; this lint only
estimates. Each line prints PASS, WARN or FAIL; any FAIL means fix the lines before the voice step.
"""
import argparse, json, os, re, sys

EMO = re.compile(r'(?:@(?P<who>[A-Za-z_][\w-]*))?(?P<e>[\U0001F000-\U0001FAFF\u2600-\u27BF][\U0001F000-\U0001FAFF\u2600-\u27BF\u200d\ufe0e\ufe0f]*)')
FACES_FALLBACK = set('🙂 😄 😂 🥰 😌 😊 😢 😭 🥺 😣 😔 😠 😤 🤢 😮 😱 😨 😰 😳 😧 🤔 😏 😼 😐 😶 😴 💪 🤩 😵‍💫 😵'.split())
BEATS = ['hook', 'context', 'doubter', 'escalation', 'stake', 'echo', 'question', 'twist', 'reveal', 'explain', 'rehook', 'ending']
BANNED = ['stop scrolling', 'wait till the end', 'wait until the end', 'follow for more', 'like and subscribe', 'so basically',
          'and then', 'so yeah', 'in conclusion', 'in this video', 'hey guys', 'today we', 'let me tell you', 'part 1', 'part one']
WEAK_OPEN = {'a', 'an', 'the', 'this', 'so', 'wait', 'hey', 'today', 'once', 'there', 'did', 'have', 'ever', 'imagine', 'meet'}
NUMWORDS = set('one two three four five six seven eight nine ten eleven twelve twenty thirty forty fifty hundred thousand million billion '
               'half double triple first last only every zero no'.split())
rows = []

def mark(ok, warn, label, detail):
    s = 'PASS' if ok else ('WARN' if warn else 'FAIL')
    rows.append(s); print(f'{s:4}  {label}: {detail}')

def info(label, detail): print(f'INFO  {label}: {detail}')

def load_face_map(kit):
    for p in filter(None, [os.environ.get('GCC_KIT'), kit and os.path.join(kit, 'engine'), kit]):
        if os.path.isdir(os.path.join(p, 'gcc')):
            sys.path.insert(0, p)
            try:
                from gcc.emoji import face_for
                return face_for
            except Exception: pass
    return lambda e: e.replace('\ufe0f', '') if e.replace('\ufe0f', '') in FACES_FALLBACK else None

def clean(t):
    t = EMO.sub('', t)
    return re.sub(r'\s+([,.!?;:])', r'\1', re.sub(r'\s+', ' ', t)).strip()

def words_of(t): return [w for w in re.findall(r"[A-Za-z0-9][A-Za-z0-9'\-]*", clean(t))]

def est_clock(cfg):
    """Estimated start and end of every line, in seconds. Fitted on Kokoro af_heart (Dec 2026, golden key test):
    a line takes about 0.16 s + 60/(220*speed) s a word + 0.28 s for each sentence or clause break inside it.
    The estimate is good to about half a second a line; the real clock comes from words.json after the voice."""
    sp = float(cfg.get('speed', 1.08)); t = float(cfg.get('lead', 0.15)); out = []
    for ln in cfg['lines']:
        w = len(words_of(ln['text']))
        breaths = len(re.findall(r'[.!?;:,]\s', clean(ln['text'])))
        t += float(ln.get('gap', 0.3)); d = 0.16 + w * 60 / (220 * sp) + 0.28 * breaths
        out.append((t, t + d)); t += d
    return out, t + float(cfg.get('tail', 0.4))

def first_chunk(text):
    ws = clean(text).split(); out = []
    for w in ws[:3]:
        out.append(w)
        if w[-1:] in '.?!,;:': break
    return ' '.join(x.strip('.,!?;:') for x in out).upper()

def mode_of(d):
    return 'micro' if d <= 35.5 else 'standard' if d <= 60.5 else 'extended' if d <= 180 else 'too long'

def main():
    ap = argparse.ArgumentParser(); ap.add_argument('story'); ap.add_argument('--ending', choices=['loop', 'bridge', 'button', 'payoff'])
    ap.add_argument('--kit', help='kit folder (for the exact emoji face map)'); a = ap.parse_args()
    cfg = json.load(open(os.path.join(a.story, 'lines.json'), encoding='utf-8-sig'))
    raw = open(os.path.join(a.story, 'lines.json'), 'rb').read(3)
    L = cfg['lines']; texts = [clean(l['text']) for l in L]
    beats = [l.get('beat', '') for l in L]
    ending = a.ending or cfg.get('ending', 'loop')
    clock, total = est_clock(cfg)
    mode = cfg.get('mode') or mode_of(total)
    nwords = sum(len(words_of(t)) for t in texts)
    print(f'== {os.path.basename(os.path.normpath(a.story))}: {len(L)} lines, {nwords} words, about {total:.1f} s estimated, '
          f'{mode.upper()} mode, ending {ending}\n')

    # -- file and voice settings
    mark(raw != b'\xef\xbb\xbf', False, 'File', 'UTF-8 without a byte-order mark' if raw != b'\xef\xbb\xbf' else 'has a byte-order mark: save as UTF-8 without BOM')
    lead, speed, tail = cfg.get('lead', 0.15), cfg.get('speed', 1.0), cfg.get('tail', 0.4)
    mark(lead <= 0.02, lead <= 0.08, 'lead', f'{lead} (set 0.0: first syllable at 0:00)')
    mark(1.06 <= speed <= 1.10, 1.04 <= speed <= 1.12, 'speed', f'{speed} (1.06 to 1.10, start at 1.08)')
    tmax = 0.2 if ending in ('loop', 'payoff') else 0.25
    mark(0.1 <= tail <= tmax, tail <= 0.3, 'tail', f'{tail} (0.1 to {tmax} for a {ending} ending)')
    tw = next((i for i, b in enumerate(beats) if b == 'twist'), None)
    bad_gaps = []
    for i, l in enumerate(L):
        g = l.get('gap', 0.3)
        allowed = 0.45 if (i == tw or i == len(L) - 1) else 0.25
        if i == 0 and g > 0.0: bad_gaps.append(f'line 1 gap {g} (must be 0)')
        elif g > allowed: bad_gaps.append(f'line {i + 1} gap {g} (max {allowed})')
    mark(not bad_gaps, len(bad_gaps) <= 1 and all('must' not in b for b in bad_gaps), 'Gaps',
         '; '.join(bad_gaps) or 'all 0 to 0.25, punch gaps only before the twist and the last line')

    # -- beats
    missing = [b for b in ('hook', 'doubter', 'escalation', 'stake', 'twist') if b not in beats]
    if mode == 'micro': missing = [b for b in missing if b not in ('stake',)]
    unknown = sorted({b for b in beats if b and b not in BEATS})
    mark(not missing and not unknown and beats[0] == 'hook', not unknown and beats[0] == 'hook', 'Beats',
         f'missing {missing}' if missing else (f'unknown {unknown}' if unknown else ' > '.join(b or '?' for b in beats)))
    n_esc = beats.count('escalation') + beats.count('stake')
    need = 2 if mode == 'micro' else 3
    mark(n_esc >= need, n_esc >= need - 1, 'Escalations', f'{n_esc} escalation beats incl. the stake jump (need {need}, each a bigger number, new proof or a reversal)')

    # -- hook
    hw = words_of(L[0]['text']); fc = first_chunk(L[0]['text'])
    mark(8 <= len(hw) <= 16, 6 <= len(hw) <= 18, 'Hook length', f'{len(hw)} words: "{texts[0]}"')
    by3 = sum(1 for i, (s, e) in enumerate(clock) for k in range(len(words_of(texts[i]))) if s + (e - s) * (k + 0.5) / max(1, len(words_of(texts[i]))) < 3.0)
    mark(by3 >= 7, by3 >= 5, 'Hook by 0:03', f'about {by3} words said by 3 s')
    w0 = fc.split()[0].lower() if fc else ''
    strong = any(x.lower() in NUMWORDS for x in fc.split()) or w0 not in WEAK_OPEN
    mark(strong, False, 'First caption chunk', f'"{fc}" (the mute hook text: must carry the anomaly alone; '
         f'{"ok" if strong else "starts on a weak word"}). Judge it: would a muted stranger see what is wrong?')
    low = ' '.join(texts).lower()
    hits = [b for b in BANNED if re.search(r'\b' + re.escape(b) + r'\b', low)]
    mark(not hits, False, 'Banned phrases', ', '.join(hits) or 'none')

    # -- sentences and lines
    sents = [s.strip() for s in re.split(r'(?<=[.!?])\s+', ' '.join(texts)) if s.strip()]
    lens = [len(words_of(s)) for s in sents]; avg = sum(lens) / max(1, len(lens))
    body = [(n, s) for n, s in zip(lens, sents) if not texts[0].startswith(s)]
    longest = max(body or [(0, '')])
    mark(avg <= 12 and longest[0] <= 16, avg <= 14, 'Sentence length', f'average {avg:.1f}; longest {longest[0]}: "{longest[1][:60]}"')
    longl = [(i + 1, len(words_of(t))) for i, t in enumerate(texts) if len(words_of(t)) > 16]
    mark(not longl, len(longl) <= 1, 'Line length', ', '.join(f'line {i} has {n} words (split it: Kokoro rushes long lines)' for i, n in longl) or 'none over 16 words')
    digits = [t for t in texts if re.search(r'\d', t)]
    mark(not digits, True, 'Numbers', f'digits in {len(digits)} lines: write them as words' if digits else 'written as words')
    talk = [(i + 1, l) for i, l in enumerate(L) if l.get('who', 'narr') != 'narr']
    longq = [(i, len(words_of(l['text']))) for i, l in talk if len(words_of(l['text'])) > 10]
    mark(bool(talk) and not longq, bool(talk) or mode == 'micro', 'Character lines',
         (f'{len(talk)} quoted lines' + (f'; too long: {longq}' if longq else '')) if talk else 'no character speaks: give the doubter one short line')
    names = sorted({w.strip('.,!?;:"\'') for t in texts for i, w in enumerate(t.split()) if i and w[:1].isupper() and w.strip('.,!?;:"\'') not in ('I',)
                    and not re.search(r'[.!?]$', t.split()[i - 1])})
    info('Capitalised words', ', '.join(names) or 'none' + ' (one character name at most; places and days are fine)')

    # -- positions on the estimated clock
    def pos(b):
        i = next((k for k, x in enumerate(beats) if x == b), None)
        return None if i is None else clock[i][0] / total * 100
    if mode != 'micro':
        p = pos('stake'); mark(p is not None and 45 <= p <= 60, p is not None and 40 <= p <= 65, 'Stake jump (est.)', f'{p:.0f}% (45 to 60%)' if p is not None else 'no stake beat')
    p = pos('twist'); mark(p is not None and 60 <= p <= 78, p is not None and 45 <= p <= 82, 'Twist (est.)', f'{p:.0f}% (60 to 78%)' if p is not None else 'no twist beat')
    if mode == 'extended':
        p = pos('rehook'); mark(p is not None and 25 <= p / 100 * total <= 35, p is not None, 'Re-hook (est.)', f'{p / 100 * total:.0f} s (0:25 to 0:35)' if p else 'none')
    esc_t = [clock[i][0] for i, b in enumerate(beats) if b in ('doubter', 'escalation', 'stake', 'twist', 'reveal', 'rehook')]
    gaps = [round(b - a, 1) for a, b in zip([0.0] + esc_t, esc_t)]
    mark(max(gaps or [0]) <= 12, max(gaps or [0]) <= 15, 'Escalation spacing (est.)', f'longest {max(gaps or [0])} s between story beats (5 to 12 s)')
    lo, hi = {'micro': (15, 35), 'standard': (36, 60), 'extended': (61, 180)}.get(mode, (15, 180))
    mark(lo - 2 <= total <= hi + 2, 15 <= total <= 180, 'Length (est.)', f'about {total:.1f} s for {mode} ({lo} to {hi} s); the real clock comes from the voice')

    # -- emoji faces
    face_for = load_face_map(a.kit); unknown_e, nowho, close = [], [], []
    for i, l in enumerate(L):
        tags = list(EMO.finditer(l['text']))
        for m in tags:
            if not face_for(m.group('e')): unknown_e.append(m.group('e'))
            if not (m.group('who') or l.get('face') or (l.get('who', 'narr') != 'narr') or cfg.get('face')): nowho.append(i + 1)
        pre = [len(words_of(l['text'][:m.start()])) for m in tags]
        close += [i + 1 for x, y in zip(pre, pre[1:]) if y - x < 2]
    n_e = sum(len(EMO.findall(l['text'])) for l in L)
    mark(not unknown_e and not nowho, not unknown_e, 'Emoji faces',
         f'{n_e} face changes' + (f'; not in the map: {unknown_e}' if unknown_e else '') + (f'; no character on lines {nowho}' if nowho else '')
         + (f'; under 2 words apart on lines {close} (held under 12 frames)' if close else ''))
    if n_e and L[0]['text'].lstrip()[:1] and not EMO.match(L[0]['text'].lstrip()):
        info('Frame 0 face', 'no emoji before the first word: set start={...} in emoji_tracks to a reacting face')

    # -- ending
    last = texts[-1]
    if ending == 'loop':
        seam = last.rstrip() + ' ' + texts[0][0].lower() + texts[0][1:]
        runs = not re.search(r'[.!?]$', last.strip())
        mark(runs, False, 'Loop seam', f'"...{seam[-90:]}" (the last line must run into the hook as one sentence; read it aloud)')
    elif ending == 'payoff':
        nw = len(words_of(last))
        ok = bool(re.search(r'[.!]$', last.strip())) and nw <= 18
        mark(ok, nw <= 22, 'Payoff', f'"{last}" ({nw} words; a short ironic line about what still holds today, ending on its last word)')
    elif ending == 'bridge':
        ok = re.search(r'related video|full story|part two|part 2|next video', last.lower())
        mark(bool(ok), True, 'Bridge', f'"{last}" (1 to 3 s, points at the Related Video)')
    else:
        hookw = {w.lower() for w in words_of(texts[0]) if len(w) > 3}
        back = hookw & {w.lower() for w in words_of(last)}
        mark(bool(back), True, 'Callback', f'last line shares {sorted(back) or "no word"} with the hook')

    # -- echo pair and pivot (optional devices)
    ei = [i for i, b in enumerate(beats) if b == 'echo']
    if ei:
        tail4 = lambda t: [w.lower() for w in words_of(t)][-4:]
        pairs_ok = len(ei) == 2 and ei[1] == ei[0] + 1 and tail4(texts[ei[0]]) == tail4(texts[ei[1]])
        mark(pairs_ok, len(ei) == 2, 'Echo pair', f'lines {ei} (two lines in a row with the same ending, opposite openers)')
    exp = [i for i, b in enumerate(beats) if b in ('twist', 'reveal', 'explain')]
    if exp and not any(texts[i].lower().startswith('you see') for i in exp):
        info('Pivot', 'no explanation line opens with "You see," (the reference opens the real reason that way in 14 of 20 videos)')

    # -- shot plan, if written
    sp = os.path.join(a.story, 'shots.json')
    if os.path.exists(sp):
        plan = json.load(open(sp, encoding='utf-8-sig'))['plan']
        marks = [0.0, total]
        for e in plan:
            if e.get('do') in ('cut', 'punch', 'glint', 'glow', 'enter', 'crane'):
                s, d = clock[e['line']]; d -= s; k = e.get('at')
                if isinstance(k, str):
                    ws = [w.lower().strip(".,!?;:'") for w in words_of(texts[e['line']])]
                    k = ws.index(k.lower()) if k.lower() in ws else 0
                marks.append(s + d * (k or 0) / max(1, len(words_of(texts[e['line']]))))
        for i, l in enumerate(L):
            for m in EMO.finditer(l['text']):
                s, d = clock[i]; d -= s; marks.append(s + d * len(words_of(l['text'][:m.start()])) / max(1, len(words_of(texts[i]))))
        marks = sorted(marks); holes = max((round(b - a, 1), round(a, 1)) for a, b in zip(marks, marks[1:]))
        mark(holes[0] <= 4.0, holes[0] <= 5.0, 'Reset cadence (est.)', f'longest stretch {holes[0]} s from {holes[1]} s (cuts, punch-ins, glints, faces; 4 s at most)')
        cuts = [e for e in plan if e.get('do') == 'cut']
        mark(cuts and cuts[0].get('shot') in ('medium', 'close'), False, 'Opening shot',
             f'{cuts[0].get("shot") if cuts else "none"} (open on a medium or close shot; the wide comes later as a reset)')
    else:
        info('Shot plan', 'no shots.json yet: write it before the voice step')

    bad, warn = rows.count('FAIL'), rows.count('WARN')
    print(f'\nLINT: {"FIX" if bad else "PASS"}  ({bad} fail, {warn} warn).'
          + (' Fix the FAIL lines, then lint again before the voice.' if bad else ' Go to the voice step, then grade the real clock with shorts_check.py.'))
    return 1 if bad else 0

if __name__ == '__main__':
    sys.exit(main())
