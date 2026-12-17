"""Emoji faces: set a character's face with an emoji, in code or right inside a narration line.

    act(f, '😱')                         an emoji works anywhere an emotion name does
    face_for('😵‍💫')  -> 'dizzy'          one emoji, one face (EMOJI_FACES below)

In a story's lines.json, put an emoji just before the word where the face should change:

    {"who": "narr", "text": "At first, 😂 she laughed. Then 😵‍💫 the room started to spin.", "face": "nena"}

The emoji is taken out before the voice is made and never shows in the captions. Its face lands on the
start of the next spoken word (an emoji at the end of a line lands when the last word ends). Whose face it
sets: "@boy😄" names the character for that one emoji; otherwise the line's "face" key; otherwise the
speaker when a character speaks the line (who is not "narr"); otherwise lines.json's top-level "face".

In the scene:
    from gcc.emoji import emoji_tracks
    FACES = emoji_tracks('stories/<story>/lines.json', 'stories/<story>/words.json')
    pose = acting.perform(f, 'listen', FACES['nena'], seed=8)      # the face follows the emojis

Rules from the acting notes still hold: a face holds at least 12 frames (0.4 s), and the change eases
in over about 6 frames so it lands 2 frames before the word, with a blink across the change. Two emojis closer than that: the later one wins.
"""
import json, re, unicodedata

# one emoji per face (the list Kreios approved, Dec 2026). 'resolve' has no emoji yet.
EMOJI_FACES = {
    # happy and warm
    '🙂': 'happy', '😄': 'joy', '😂': 'laughing', '🥰': 'loving', '😌': 'relieved', '😊': 'proud',
    # sad and hurt
    '😢': 'sad', '😭': 'crying', '🥺': 'pleading', '😣': 'hurt', '😔': 'guilty',
    # angry
    '😠': 'angry', '😤': 'annoyed', '🤢': 'disgusted',
    # shock and fear
    '😮': 'surprised', '😱': 'shocked', '😨': 'afraid', '😰': 'nervous', '😳': 'embarrassed', '😧': 'dread',
    # thinking and cool
    '🤔': 'thinking', '😏': 'sly', '😼': 'smug', '😐': 'deadpan', '😶': 'neutral', '😴': 'tired',
    # strong
    '💪': 'determined', '🤩': 'awe',
    # new: spiral eyes and a head wobble
    '😵\u200d💫': 'dizzy',
}
# other ways the same emoji arrives (a keyboard may drop the joiner, or send the plain 😵)
ALIASES = {'😵💫': 'dizzy', '😵': 'dizzy'}
FACE_EMOJI = {v: k for k, v in EMOJI_FACES.items()}

_STRIP = re.compile('[\ufe0e\ufe0f\U0001F3FB-\U0001F3FF]')      # variation selectors and skin tones

def _norm(e):
    return _STRIP.sub('', e.strip())

def face_for(e):
    """The face name for an emoji, or None if it isn't in the map."""
    n = _norm(e)
    return EMOJI_FACES.get(n) or ALIASES.get(n) or EMOJI_FACES.get(n.replace('\u200d', '')) or ALIASES.get(n.replace('\u200d', ''))

def emoji_for(face):
    """The emoji for a face name (for notes and storyboards)."""
    return FACE_EMOJI.get(face)

def _is_emoji_char(ch):
    o = ord(ch)
    return (0x1F000 <= o <= 0x1FAFF or 0x2600 <= o <= 0x27BF or o in (0x200D, 0xFE0F, 0xFE0E)
            or 0x1F3FB <= o <= 0x1F3FF)

# an emoji run, with an optional "@name" right before it
_TAG = re.compile(r'(?:@(?P<who>[A-Za-z_][\w-]*))?(?P<e>[\U0001F000-\U0001FAFF\u2600-\u27BF][\U0001F000-\U0001FAFF\u2600-\u27BF\u200d\ufe0e\ufe0f]*)')

def split_tags(text):
    """Take the emoji tags out of a line. Returns (clean_text, tags) where each tag is
    dict(word=index into clean_text.split() it lands on, at='start' or 'end', who=name or None, face=name, emoji=e).
    Emojis that are not in the map are dropped from the text and reported with face=None."""
    tags, pieces, pos = [], [], 0
    for m in _TAG.finditer(text):
        pieces.append(text[pos:m.start()]); pos = m.end()
        before = ''.join(pieces)
        tags.append(dict(nwords=len(before.split()), who=m.group('who'), emoji=m.group('e'), face=face_for(m.group('e'))))
    pieces.append(text[pos:])
    clean = re.sub(r'\s+', ' ', ''.join(pieces)).strip()
    clean = re.sub(r'\s+([,.!?;:])', r'\1', clean)
    n = len(clean.split()); out = []
    for t in tags:
        i = t['nwords']               # the next word after the emoji ("word😱 next" and "word 😱next" both land on "next")
        if i < n: out.append(dict(word=i, at='start', who=t['who'], face=t['face'], emoji=t['emoji']))
        else: out.append(dict(word=max(0, n - 1), at='end', who=t['who'], face=t['face'], emoji=t['emoji']))
    return clean, out

def clean_text(text):
    """The line as it is spoken and captioned: emojis and @names taken out."""
    return split_tags(text)[0]

def face_beats(lines_cfg, words_json):
    """[(seconds, who, face)] for every emoji in lines.json, timed by the words in words.json.
    lines_cfg / words_json: dicts or paths. Lines and segments are matched in order."""
    if isinstance(lines_cfg, str): lines_cfg = json.load(open(lines_cfg, encoding='utf-8'))
    if isinstance(words_json, str): words_json = json.load(open(words_json, encoding='utf-8'))
    segs = words_json['segments']; default = lines_cfg.get('face')
    beats = []
    for ln, seg in zip(lines_cfg['lines'], segs):
        clean, tags = split_tags(ln['text'])
        words = seg['words']
        if not tags or not words: continue
        speaker = ln.get('who', 'narr')
        line_who = ln.get('face') or (speaker if speaker != 'narr' else default)
        for t in tags:
            if t['face'] is None:
                print(f"emoji {t['emoji']!r} is not in the face map; skipped"); continue
            who = t['who'] or line_who
            if not who:
                print(f"emoji {t['emoji']} in {clean!r} has no character (add \"face\" to the line or lines.json)"); continue
            w = words[min(t['word'], len(words) - 1)]
            beats.append((w['s'] if t['at'] == 'start' else w['e'], who, t['face']))
    return sorted(beats)

def emoji_tracks(lines_cfg, words_json, fps=30, start=None, ease=6, hold=12, lead=2):
    """{who: acting.Track} built from the emoji beats. start: {who: face at frame 0} (default 'neutral').
    Each change eases in over `ease` frames ending `lead` frames before the word (the study: reactions land
    0-3 frames ahead of the word); a face shorter than `hold` frames is dropped."""
    from .acting import Track
    start = start or {}
    per = {}
    for t, who, face in face_beats(lines_cfg, words_json):
        per.setdefault(who, []).append((max(1, int(round(t * fps)) - lead), face))
    for who in start: per.setdefault(who, [])
    tracks = {}
    for who, keys in per.items():
        ks = [(0, start.get(who, 'neutral'))]
        for fr, face in keys:
            fr = max(fr, ks[-1][0] + 1)
            if fr - ks[-1][0] < hold and len(ks) > 1: ks[-1] = (ks[-1][0], face)   # too quick: the later face wins
            else: ks.append((fr, face))
        tracks[who] = Track(ks, blend_frames=ease)
    return tracks

def table():
    """The map as text, grouped like the notes."""
    return '\n'.join(f'{e}  {n}' for e, n in EMOJI_FACES.items())

if __name__ == '__main__':
    import sys
    if len(sys.argv) == 3:
        for t, who, face in face_beats(sys.argv[1], sys.argv[2]):
            print(f'{t:7.2f}s  {who:10s} {emoji_for(face) or ""}  {face}')
    else:
        print(table())
