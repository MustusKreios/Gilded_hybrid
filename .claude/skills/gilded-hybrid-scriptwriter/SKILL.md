---
name: "gilded-hybrid-scriptwriter"
description: "Turns a raw story into a graded Gilded Hybrid Shorts script, shot plan and packaging, then runs the gilded-hybrid build through to a graded video. Use when the user gives a story for a Gilded Hybrid short."
---

# Gilded Hybrid Script Writer

The user's workflow: **they give the story, you write the script, then the pipeline keeps going.** This skill is the script step and the hand-off. It never changes the look (that is **gilded-hybrid**) or the retention numbers (that is **gilded-hybrid-shorts**); it applies them. Read both of those skills before you start, every time.

The helper scripts and templates named below come in the gilded-hybrid-scriptwriter.skill package. If they aren't where you work, apply the same rules by hand.

## 0. When to stop and ask (only these)

Work straight through. Stop only for:
1. **Paid steps:** a paid voice (ElevenLabs or any service that spends credits) or a paid render (Modal GPU). Kokoro and the local CPU render are free and need no yes.
2. **A Tagalog or Taglish story:** Kokoro has no Tagalog voice. Say so, and route language, narrator and cadence to **ph-viral-showrunner** (Teka Lang), keeping this skill's beat sheet and shot plan.
3. **A fact the story cannot stand without** and that you cannot settle by search (a real person's name, a real price that the twist depends on). Otherwise assume, and list each assumption in the report.

Everything else (mode, ending, voice, names for unnamed characters, which detail to cut) you decide, say in one line, and keep going.

## 1. Story audit (before any line)

Write the audit into `stories/<name>/script.md` (template: `references/script_template.md`):
- **Logline** in one sentence: who, the gold object, the anomaly, the twist.
- **The one gold object.** Gilded Hybrid gilds exactly one object. If the story has none, pick the object the twist turns on.
- **Characters**, at most 4 speaking or reacting standees, plus walk-ons. Give each a one-word look note.
- **Sets**, at most 2 for STANDARD (each new set costs a build); reuse the kit's demo sets where they fit.
- **Facts a sharp viewer will check** (gold is not magnetic; a timeline that holds; a price that is believable). Fix the story or make the joke plain in the line.
- **True stories: a fact block with sources.** When the story is real (a person, a place, a date), write a `Facts` list at the top of `script.md`: one fact a line, each with where it came from ("Broughton Suspension Bridge, 12 April 1831, 74 men marching four across: Wikipedia, Broughton Suspension Bridge"). Every number, name and date in `lines.json` must trace to one fact line. Anything you invent for the telling (a whistle, a joke, an inner thought) is marked `dramatised` in the list, so it never reads as a claim.
- **Cuts:** every detail that does not raise a number, add a doubter, or set up the twist goes.

## 2. Mode and word budget

Kokoro `af_heart` at speed 1.08 reads about **0.25 s per word, plus 0.28 s per comma or full stop inside a line, plus 0.16 s per line** (measured; `script_lint.py` uses this clock).

| Mode | Length | Words | Lines | Shots |
|---|---|---|---|---|
| micro | 15 to 35 s | 45 to 100 | 6 to 9 | 4 to 8 |
| standard (default) | 36 to 60 s | 110 to 170 | 12 to 17 | 10 to 16 |
| extended | 61 to 180 s | 170 to 520 | 18+ | stacked arcs of 25 to 40 s |

Pick the shortest mode the story fits. Never pad.

## 3. Beat sheet (standard mode; percentages of the total)

| Beat tag | Where | Rule |
|---|---|---|
| `hook` | 0% | 8 to 16 words, all spoken by 3 s. The **first caption chunk (first 3 to 4 words) carries the anomaly** on mute: start on the object, number or verb, never "A", "The", "So", "Wait", "Imagine", "Did you". A paradox stated as plain fact, no setup, in one of three shapes: someone did something that sounds dumb or impossible, with stakes ("Seventy-four soldiers knocked down an iron bridge just by walking across it."); "If you X, you'd Y"; "X is illegal, yet ...". Present tense, except that a true story may state its real outcome in the past tense (proof first) before the telling switches to the present. |
| `context` | 5 to 12% | One clause of setup while the story moves. Names the hero. Open on when and where, in the present tense, with one concrete detail ("It's 1831, and the brand new bridge is the pride of the whole town."). |
| `doubter` | 12 to 20% | A character mocks the gold object, in a quoted line of 10 words or fewer. Brings a second face. A second doubter mid-story is a good cheap reset. When nobody in the story would mock it (a crowd, a true event), use an expectation flip instead and tag it `doubter`: "A normal person would slow down, but these guys think it's hilarious." One or two per video. |
| `escalation` | 15 to 45% | Two to four time jumps ("Two days later", "Next morning"), each raising one number. One every 5 to 12 s. |
| `stake` | 45 to 60% | The biggest number, the scariest consequence. Gets a punch-in, a glow and a boom in the shot plan. |
| `echo` | optional, right after the stake | A mirrored pair: two short lines with the same ending and opposite openers ("Luckily, the river was only two feet deep." / "Unluckily, the river was only two feet deep."). Gap 0.2 to 0.25 between them; the second gets a face change or punch-in. Kokoro can't change its delivery, so the joke comes from the words. At most one pair per video. |
| `question` | just after the stake | The viewer's own question, asked by the narrator. |
| `twist` | 60 to 78% | The reveal that recasts the object. Gap 0.35 to 0.45 before it. |
| `reveal` / `explain` | after the twist | One plain explanation with an everyday comparison, in at most three lines. Open it with the pivot "You see," and give the comparison as a question the viewer has lived ("Ever pushed a kid on a swing?"); then one line that maps it back onto the story ("Seventy-four men stepping together were pushing that bridge like a swing."). When the real reason is itself the surprise, the "You see," line is the `twist` and sits in the 60 to 78% window. No lecture. |
| `rehook` | extended mode only, 0:25 to 0:35 | A new set or a new standee. |
| `ending` | last 10 to 15% | Exactly one ending (section 5). |

Micro mode compresses this to hook, doubter, two escalations, question, twist plus loop.

A true story told at the reference channel's pace (about 3.7 words a second, 200 to 220 words for 55 s) is too long for Kokoro: at speed 1.08 it reads about 3 words a second, so the same story needs 150 to 170 words for standard mode. Cut setting and repeat words, never the hook, the stake, the twist or the payoff.

## 4. Write `lines.json`

The kit's normal file plus two optional keys the voice step ignores (`mode`, `ending` at the top; `beat` on each line):

```json
{"voice": "af_heart", "speed": 1.08, "lang": "en-us", "lead": 0.0, "tail": 0.15, "face": "mateo",
 "mode": "standard", "ending": "loop",
 "lines": [
  {"beat": "hook", "who": "narrator", "text": "😮 One bread roll just bought a solid gold key.", "gap": 0.0},
  {"beat": "doubter", "who": "buddy", "text": "😂 You sold breakfast for a brass keychain!", "gap": 0.15}]}
```

Rules (the lint checks every one):
- `lead` 0.0, `speed` 1.06 to 1.10 (1.08 default), `tail` 0.1 to 0.25 (0.1 to 0.2 for a loop).
- `gap` 0 to 0.25 between lines; 0.35 to 0.45 before the twist and before the final line only.
- Sentences average 12 words or fewer, none over 16. One idea per line; one line is usually one shot.
- Numbers as words ("five hundred dollars"), because the captions burn the text as written.
- Active voice, 6th to 8th grade words, a light joke or comparison about every 10 s.
- **Emoji faces** go at the start of a line or right before the word where the face changes (`😮 One bread roll...`, `...every payment now, 😮 because`). Only faces from the kit's map (`gcc.emoji`); `@name😮` sets another character's face. The hero's frame-0 face must read on a medium or close shot.
- Every line has a picture: write each line so the set and the standees can show it literally (the boots on the planks, the bolt snapping). If a line cannot be shown, cut it or give it a prop.
- Banned: "stop scrolling", "wait till the end", "follow for more", "like and subscribe", "so basically", "and then", "so yeah", any recap, any "Part 1".

## 5. Endings: pick one, write it exactly

- **loop (default):** the last line runs grammatically into the hook and ends without a full stop (`...he bites every payment now, because` then `One bread roll just bought a solid gold key.`). In the shot plan, the last shot's final camera key equals frame 0's, with the gold object, the standees and the faces in their frame-0 state. Sound: `music_end = total + 1`. No dim.
- **bridge:** only when a Part 2 or linked video exists. Pay the promise, then one 1 to 3 s line pointing on.
- **button:** a callback to the hook with the closing glow under the last 2 to 4 words; use only when a loop would bend the wording.
- **payoff:** for true stories and "why" stories. The last line states what still holds today because of the story, as an irony against the hook ("So now, the best drilled soldiers in the world cross every bridge like a crowd of tourists."). Short, ends on its last word with a full stop, no dim, `tail` 0.1 to 0.2. A rule or result line may come just before it ("Nobody died, but the army made a rule: never cross a bridge in step."). Where the wording allows, end the payoff on "because" and loop it into the hook instead; that keeps the loop's replay value.

## 6. Write `shots.json`

One entry per planned reset, tied to a line and a word (full format in `scripts/shot_plan.py`):

```json
{"set": "bakery", "plan": [
  {"line": 0, "do": "cut", "shot": "medium", "what": "Mateo holds the key up, the tourist beside him"},
  {"line": 0, "do": "glint", "at": "gold"},
  {"line": 7, "do": "punch", "at": "fifty"}, {"line": 7, "do": "glow", "at": "fifty"},
  {"line": 7, "do": "sfx", "name": "boom", "at": "fifty"}]}
```

- A reset at least every 2 to 4 s, never over 4 s: cuts, punch-ins, cranes, glints, glows, entrances, and emoji face changes on a medium or close shot all count.
- Each entry's `what` names the prop or action that shows that line's words literally; the reference channel illustrates every sentence, and props carry the jokes.
- Frame 0 is a medium or close shot with the gold object, a reacting face and room for the first caption.
- Never put a face change on a wide shot; it will not read.
- Sound cue names come from `hybrid/sound.py`: whoosh, take_sting, shimmer, pluck, boom, coin_drop, tick, crinkle.

## 7. Grade before the voice (lint loop)

```bash
python <skill>/scripts/script_lint.py stories/<name> --kit .
```
Fix every FAIL and rerun, at most three passes; then fix WARNs that are cheap. Typical fixes: move the stake later by adding a doubter beat or lengthening context; split a long sentence; rewrite a weak first caption chunk.

## 8. Voice, then grade the real clock

```bash
python -m hybrid.voice_kokoro stories/<name>                       # free, offline
python <shorts-skill>/scripts/shorts_check.py stories/<name> --kit . --ending loop
```
Before the shot plan exists the checker reports DUMP on reset cadence only (no cuts passed yet); every other line must PASS. Fix lines and re-voice if not.

## 9. Shot plan in frames

```bash
python <skill>/scripts/shot_plan.py stories/<name>
```
It writes `plan_frames.json` (cuts land 3 frames before their word; events, cues, turn, stake, faces, loop seam) and prints the exact checker command. Fix any shot longer than 4 s without a reset, or a face on a wide shot, in `shots.json` and rerun.

## 10. Hand off to the gilded-hybrid build

Follow **gilded-hybrid**'s "How to build a shot" and "Voice, sound and captions", reading every frame and time from `plan_frames.json`:
1. `stories/<name>/scene.py`: build the sets and standees; camera keys per shot from `plan_frames.json["shots"]`; punch-ins, glints and glows on their event frames; mouths only on quoted lines; for a loop, the last key equals the first.
2. Contact sheet at `HYB_SS=1` (`scene.py sheet out/<name>_sheet.png`); look at it; reframe until the gold object and every face read.
3. Render at `ss=2` on the local CPU (free). A Modal GPU render needs the user's yes.
4. `stories/<name>/sound.py`: cues from `plan_frames.json` (a whoosh 0.22 s before each cut, a shimmer on glints, named sfx on their words), then `master(...)` with `music_end` per the ending. Template: `references/sound_template.py`.
5. Captions: copy `words.json` to `out/<name>_caption_words.json` with the first word's start set to 0.0, so the first caption chunk is on frame 0 (the mute hook), then `python -m hybrid.captions out/<name>_silent.mp4 out/<name>_caption_words.json out/<name>_9x16.mp4 --audio out/<name>_mix.wav`. Leave `words.json` itself as the voice wrote it.
6. Final grade: the checker command `shot_plan.py` printed, plus `--video out/<name>_9x16.mp4`. READY or fix and re-render only the shots that failed.

## 11. Packaging bundle (into `script.md`)

- 3 titles under 50 characters (curiosity, contradiction, stakes); no spoiler, no "Part 1".
- Cover frame: a frame number from the contact sheet with the gold object, one readable face and a caption, never a dimmed frame.
- One plain description sentence in the viewer's search words; 0 to 3 hashtags.
- A pinned comment that asks the story's question, not "like and subscribe".
- The ending line written out exactly, and the fact checks with how each was settled.

## 12. Report

Lead with READY or DUMP and the video. Then: the script (or `script.md`), the assumptions you made, the grades (lint, checker, final), and anything that needs the user (a paid step, a fact). Keep it short.

## Files

- `scripts/script_lint.py`: pre-voice lint of `lines.json` (+ `shots.json`), PASS/WARN/FAIL per rule, exit 1 on any FAIL.
- `scripts/shot_plan.py`: `shots.json` + real voice timing to `plan_frames.json` and the checker command.
- `references/script_template.md`: the `script.md` layout (audit, beat sheet, lines, shots, packaging, grades).
- `references/sound_template.py`: a `sound.py` that reads `plan_frames.json`.
- `references/golden_key_example/`: a full worked story (raw story in, `script.md`, `lines.json`, `shots.json`, grades) that passed READY.