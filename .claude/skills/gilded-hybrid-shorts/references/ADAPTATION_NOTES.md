# How the universal Shorts playbook was adapted (December 17, 2026)

Sources read: the user's Universal YouTube Shorts Retention Playbook (pasted), the gilded-hybrid skill and STYLE_NOTE, the emoji-faces starter kit (captions.py, sound.py, voice_kokoro.py, gold_coin_sample, emoji_faces_test), ph-viral-showrunner, youtube-readiness-grader, the universal long-form playbook. None of them was changed.

## What fits as is
Frame-1 scroll-stop, no greetings or bait, curiosity x stakes hooks, but/therefore escalation, duration modes, mute-first captions, 9:16 safe zones, zero-padding, no verbal CTA, title and pinned-comment rules, post-publish diagnostics. The gilded-hybrid story shape (hook, doubter, three escalations, narrator question, twist, explanation, callback) already matches the STANDARD spine.

## Clashes and how each was resolved

| Clash | Universal playbook | Gilded Hybrid as built | Resolution |
|---|---|---|---|
| Pace | 160-190 WPM, vary pace in delivery | Kokoro has one speed per story; Candy Coin at 1.12 measures 212 WPM, emoji test at 1.08 measures 173 | Target 170-200 WPM measured from words.json; speed 1.06-1.10; contrast from sentence length and gaps, not speed; split lines over 260 WPM |
| First syllable | voice at 0:00.0 | `lead` 0.15, first word at 0.18 s | `lead` 0.0; READY by 0.10 s |
| Pauses | max 0.3 s, punch beats 0.2-0.5 | kit gaps 0.3-0.35, skill "under 0.5 s" | 0-0.25 between lines; 0.35-0.45 only before the twist and the final line |
| Micro-resets every 2-4 s | state changes | "camera always moves", one continuous move per scene; Candy Coin has a 5.7 s shot | A slow drift is not a reset. Resets = cuts, camera key turns (punch-in, crane), emoji faces, glint sweeps, glow pulses, entrances, sound cues; no stretch over 4 s |
| Framing | punch-ins, one focus | standees break past about 30 degrees; faces small in wide shots | Punch-ins and cranes, never orbits; face changes only on medium or close shots; open on a medium shot, not the wide establishing shot |
| On-screen hook text | 2-5 bold words at 0:00 | no separate hook-text tool; captions show 1-3 spoken words | The first caption chunk is the hook text, so the hook's first words must carry the anomaly; optional painted sign card |
| Captions and safe zones | clear of top bar, right rail, bottom UI | captions at 72%, right 15% and left 6% margins; skill clears top 10%, bottom 20%, right 15% | Kept; added pixel bands for the focus area (y 300-1250) so captions never cover faces or the gold object |
| Mid-point | reversal at 45-60% | ph-viral-showrunner and youtube-readiness-grader want the turn near 70% | Stake jump at 45-60%, twist at 60-78%: satisfies both |
| Ending | hard cut into a loop or a 1-3 s bridge, no fade | closing dim and glow, voice tail 0.4 s, music fades at music_end; skill says the stickman format doesn't loop | Three exclusive endings: A loop (default, no dim, music_end = total + 1, last camera key = first key), B bridge, C callback button with the dim only under the final words and the cut within 0.3 s |
| Grading | analytics benchmarks plus a manual checklist | the kit measures loudness, luma, word timings | `scripts/shorts_check.py` measures most READY/DUMP lines from the kit's own files; the rest is by eye on the contact sheet |

## Demo grade: The Candy Coin (kit sample, measured by the checker)
29.1 s, MICRO, callback button ending. DUMP on one fail: a 5.7 s shot at 17.6 s ("You see, old gold coins are like old comic books...") with no cut, face or cue. Warnings: first syllable 0.18 s, pace 212 WPM with two rushed lines, tail 0.31 s, twist at 55% (early). Passes: hook by 0:03, sentence length, dead air, video length, -14.0 LUFS and -1.5 dB, luma 112 or more. Fix: split the comic-book shot with a punch-in and a glint, lead 0.0, speed 1.06, tail 0.2. It has no emoji faces (made before them).

## Demo grade: the golden key (Mateo) script, as sent to the render
Measured: 156 words over 43.5 s, so about 215 WPM; STANDARD mode. The render itself passed the kit's own checks (-13.9 LUFS, -1.5 dB, luma 107 or more). Verdict on the script: **DUMP, fixable in the lines alone.**

| Check | Result |
|---|---|
| Hook | PASS on content (paradox plus stakes, 14 words), FAIL on mute: the first caption chunk is "A SLEEPY BAKER" |
| Pace | FAIL: about 215 WPM; average sentence 15.6 words, longest 20 |
| Stake jump | PASS: the fifty-thousand offer sits at 46-57% |
| Twist | PASS on position (64-77%), FAIL on clarity: the twist line holds two ideas, and if the buddy already swapped the key, the timeline of the bidding war doesn't hold |
| Facts | FAIL: gold isn't magnetic, so the magnet ending reads as a mistake unless the line says so |
| Ending | callback to the bread (button). No loop seam |

Rewrite of the hook and ending as a loop (lines only; the middle needs the twist split into two lines and the sentences cut to 12 words):
- Hook: "One warm bread roll just bought a solid gold key." (first chunk: ONE WARM BREAD)
- Twist, two lines: "The stamp matches a sunken royal vault." / "That same night, his buddy took it off the hook. As a fishing weight." (this also fixes the timeline)
- Last lines: "Now his buddy drags a magnet through the harbor. Gold doesn't stick to magnets. And Mateo? He checks every coin now, because" -> loops into the hook.
