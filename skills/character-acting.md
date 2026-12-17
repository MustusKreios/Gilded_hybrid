# Skill: character acting (cutout rig)

Use when a shot has people in it: talking, reacting, joking, crying, walking, casting.
Characters must act, not stand like stickers. Code: `engine/gcc/acting.py`, `engine/gcc/rig.py`.

## The acting state (one call per character per frame)

```python
pose = perform(f, intent='speak', emotion='happy', energy=0.5, weight=0.5,
               speech=TALK.at('lola', f), hit_react=0, anticip=0, attention=(2, 0), seed=3)
figure(ctx, x, y, s=1.0, face=1, pose=pose, f=f, look=LOLA)
```

| Key | Meaning |
|-----|---------|
| intent | what the body does: idle, listen, speak, awe, dread, resolve, cast, hit, flee, joke, react, plead, sulk, scold |
| emotion | the face: see the tables below (`acting.EXPRESSIONS`) |
| energy | 0..1, size of breath, sway and blinks (kids and comic characters high, elders and tired people low) |
| weight | 0..1, heavier = slower and smaller settles |
| speech | a mouth frame from lip sync, or a plain 0..1 number |
| hit_react / anticip | 0..1 flinch away / wind up before an action |
| attention | where the eyes look, in pupil pixels |

Every held shot keeps breath plus one more channel (blink, sway, cloth). Motion comes only from the frame
number and seeds, so any frame renders the same on its own.

## Faces

| Story and drama | Comedy |
|-----------------|--------|
| neutral, happy, joy, sad, hurt, crying (tear), pleading, guilty, relieved, loving, afraid, dread, angry, determined, resolve, thinking, tired, proud, awe, surprised | deadpan, smug, sly, annoyed, embarrassed (blush), nervous (sweat drop), shocked (wide eyes), laughing, disgusted, dizzy (spiral eyes, head wobble) |

Extra face keys you can set by hand: `eyes` (wide), `blush`, `sweat`, `tear` (0..1; a tear runs down above 0.5),
`dizzy` (0..1 spiral eyes that turn slowly and still blink), `blink`, `brow`, `brow_tilt`, `smile` (-1..1),
`look`, `mouth`, `mouth_w`. `acting.wobble(f, k)` gives the slow dizzy head circle (the `dizzy` face adds it by itself).

## Faces by emoji

Any face can be given as an emoji: `perform(f, 'listen', '😱')` or `act(f, '😵‍💫')`. One emoji, one face
(`engine/gcc/emoji.py`):

| Group | Emoji and face |
|-------|----------------|
| Happy and warm | 🙂 happy, 😄 joy, 😂 laughing, 🥰 loving, 😌 relieved, 😊 proud |
| Sad and hurt | 😢 sad, 😭 crying, 🥺 pleading, 😣 hurt, 😔 guilty |
| Angry | 😠 angry, 😤 annoyed, 🤢 disgusted |
| Shock and fear | 😮 surprised, 😱 shocked, 😨 afraid, 😰 nervous, 😳 embarrassed, 😧 dread |
| Thinking and cool | 🤔 thinking, 😏 sly, 😼 smug, 😐 deadpan, 😶 neutral, 😴 tired |
| Strong | 💪 determined, 🤩 awe |
| New | 😵‍💫 dizzy (😵 alone works too) |

`resolve` has no emoji yet.

**In the script.** Write the emoji in `lines.json`, just before the word where the face should change:
`"🤔 Nena watched it go round. 😮 And round. 😵‍💫 Too late."` The voice step takes it out before Kokoro
speaks, the captions never show it, and the face lands on the start of the next spoken word (an emoji at
the very end of a line lands when the last word ends). Whose face: `@boy😂` for one emoji; otherwise the
line's `"face"`; otherwise the speaker if a character says the line; otherwise `"face"` at the top of
`lines.json`. In the scene:

```python
from gcc.emoji import emoji_tracks
FACES = emoji_tracks('stories/<name>/lines.json', 'stories/<name>/words.json', start={'boy': 'happy'})
pose = perform(f, 'listen', FACES['nena'], speech=TALK.at('nena', f), seed=8)
```

Each change eases in over 6 frames and finishes on the word; a face held less than 12 frames gives way to
the next one. `FACES['nena'].name_at(f)` tells you the face in force, to pick a gesture for it.
Check the beats with `python engine/gcc/emoji.py stories/<name>/lines.json stories/<name>/words.json`.

## Gestures
rest, point, reach, raise, both_up, cast, push, shield, heart, think, shrug, beckon, hold_out, wave,
facepalm, hips, arms_crossed, plead, cover_mouth, hug_self, present.

## Timing

1. Anticipation (0.15 to 0.4 s, pull the opposite way), 2. action, 3. follow-through (cloth and hands settle
after the body), 4. hold a readable pose, 5. recover.
- Change expression on the word where the line turns (an emoji before that word does it); hold each
  expression at least 12 frames. Dizzy reads best held 1 s or more, in a medium or close shot.
- Lead with eyes and brows, then the head, then the arms. Never animate everything at once.
- **Comedy:** `beat_pause(line_end_s, 0.3..0.8)` for the silent beat, then `take()` (dip, snap past the pose,
  hold, settle) or `double_take()`; `laugh()` for a laugh; a quick camera push or tiny shake on the take.
- **Drama and sympathy:** longer holds, `Track()` to ease from hurt to crying over a second or two,
  `sob()` for shoulder shudders, slower camera, light falling on the face, no jokes in the frame.
- **Listening is acting:** the one not talking still blinks, breathes, and reacts on the other's key words.

## Face detail by shot size
Wide: silhouette and eye dots. Medium: eyes, brows and the mouth shape. Close: everything, including tears,
blush, the dizzy spirals and the talking mouth.

## Do not
- T-poses or a whole body sliding with no limb or face change.
- Random jitter on every joint every frame.
- Photoreal faces, gradient tears, soft shading.
- Full phoneme lip sync for every sound: the mouth opens with the voice's loudness and changes shape with
  its brightness, which reads well at this style's scale.
