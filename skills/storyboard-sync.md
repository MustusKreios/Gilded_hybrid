# Skill: storyboard sync (script to shot list to render)

Use after the script is locked and before drawing. Every narration line gets a shot; no frame is drawn
that the script did not ask for. Code: `engine/gcc/shots.py`.

## Steps
1. Get word timings for the final voice (see `skills/voice-and-captions.md`), then
   `LINES = captions.lines_from_words(...)`.
2. Write the shot list: one row per shot with start and end frame, dial (gilded, cutout, cosmos), framing
   (wide, medium, close, ecu, insert), and a note on what moves. Cut on the line that turns, a reaction, or a
   punchline, not in the middle of a word.
3. `SEQ = shots.Sequence(shots, lines=LINES)` then `SEQ.check()`: gaps, overlaps, lines with no shot,
   shots under 0.5 s, too long on one dial, picture shorter than the voice.
4. `print(SEQ.to_markdown())` and review the table before drawing.
5. Use `SEQ.cut_starts_s()` for the sound cues so effects land on the cuts.

## Shot length guidance

| Format | Guidance |
|--------|----------|
| Short-form 9:16 (TikTok, Reels, Shorts) | Hook shot at most 2 s with motion in the first frame; most shots 1.5 to 3 s; a change every 2 to 3 s; end on a frame that loops into the first |
| Comedy | Hold the setup, cut to the reaction on the beat after the punchline, hold the reaction long enough to laugh |
| Sympathy and drama | Fewer cuts, slow pushes, let silence sit after a hard line |

A shot list can also live in a JSON file (`Sequence.from_json(path, draws)`), with frames or seconds.
