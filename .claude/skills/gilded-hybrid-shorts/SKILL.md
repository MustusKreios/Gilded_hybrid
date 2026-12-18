---
name: "gilded-hybrid-shorts"
description: "Retention playbook for Gilded Hybrid YouTube Shorts: scroll-stop hooks, Kokoro pace, reset cadence, safe zones, loop or bridge endings, packaging and READY/DUMP grading. Read with gilded-hybrid when pitching, scripting, building or grading one."
---

# Gilded Hybrid Shorts Retention Playbook

Adapted from the user's Universal YouTube Shorts Retention Playbook for the Gilded Hybrid kit. The universal rules about mobile swipe psychology stay; every number here is tied to something the kit builds or can measure.

## 0. How this fits with the other skills

- **gilded-hybrid** owns the look, staging, renderer, voice files, sound kit and captions. This playbook never changes the palette, the gold-only-on-one-object rule or the standee rules. It only says how to use them for retention.
- **This playbook** owns hook timing, pace, reset cadence, the twist position, endings, packaging limits and the READY/DUMP grade for Gilded Hybrid Shorts.
- **ph-viral-showrunner** still governs Tagalog or Taglish stories (Teka Lang). Where a Tagalog project uses Gilded Hybrid, take language, narrator and cadence from that skill and the visual rules (sections 3 to 6) from here. Kokoro has no Tagalog voice.
- **youtube-readiness-grader** still grades monetization and policy. Its Shorts retention checks agree with this playbook (twist near 70%, no stretch over about 3 s without a change, intact loop).
- **youtube-packager** writes the full package. Section 9 sets the limits it must keep.
- The universal long-form playbook (145 to 165 WPM, 0.5 to 1 s pauses) does not apply to Shorts.

## 1. Audience and formula

| Dimension | Gilded Hybrid spec |
|---|---|
| Language | English (Kokoro `af_heart`, `en-us`) for Tier-1: US, UK, CA, AU, EU |
| Format | 1080x1920, 30 fps, 15 s to 3:00, muted-first viewing |
| Voice | One storyteller with energy, present tense, "you" where it pulls the viewer in, concrete numbers |
| Look | Fixed by gilded-hybrid; never named in the script |

**Distribution = Frame-1 scroll-stop + (curiosity gap x stakes) + sum(micro-resets + escalation beats) + (payoff x loop or bridge).**

1. **Scroll-stop (0:00 to 0:03):** the set, the gold object, a character with a reacting face, the first caption chunk and the first syllable are all there on frame 0.
2. **Lock-in (0:03 to 0:06):** the conflict or doubter line lands. No setup.
3. **Zero setup:** context comes as one clause or a prop in the set, while the story moves.
4. **Escalation every 5 to 12 s,** joined by "but" or "so", or the skill's time jumps ("two days later") when each jump raises a number.
5. **Stake jump at 45 to 60%,** then the **twist at 60 to 78%** (section 7).
6. **Payoff at peak energy, then one ending** (section 8): seamless loop, bridge, or callback button.

## 2. Voice settings (the voice is the clock)

Everything is timed from `voice.json` and `words.json`, so fix pace in `lines.json` before any render.

| `lines.json` key | Universal rule | Gilded Hybrid setting | Why |
|---|---|---|---|
| `lead` | first syllable at 0:00.0 | **0.0** (kit default 0.15) | Kokoro adds about 0.03 s on its own; the checker wants the first word by 0.10 s |
| `speed` | 160 to 190 WPM | **1.06 to 1.10, start at 1.08** | Measured: 1.12 gives 212 WPM (Candy Coin), 1.08 gives 173 (emoji test) |
| target pace | 160 to 190 WPM | **170 to 200 WPM**, measured first word to last | Kokoro's flat delivery tires the ear below 170; above 200 captions flash too fast to read |
| `gap` | pauses at most 0.3 s, punch beats 0.2 to 0.5 s | **0.0 to 0.25** between lines; **0.35 to 0.45** only before the twist line and before the final line | Kokoro has one speed per story, so contrast comes from gaps and sentence length |
| `tail` | zero tail | **0.1 to 0.25** | the cut lands just after the last word |

- **Pace contrast without per-line speed.** Kokoro reads every line at the same speed. Speed up escalations with short clauses and zero gaps. Slow the moment before the twist with a short question line, a 0.4 s gap, then a short reveal line.
- **Rushed lines.** Kokoro packs long lines tight: a line over 260 WPM in `words.json` reads rushed. Split it into two lines.
- **Numbers and names.** Write numbers as words when the digits read badly ("fifty thousand"). One character name at most.
- **File hygiene.** Save `lines.json` as UTF-8 without a byte-order mark, or the voice step fails on Windows.

## 3. Frame 1: the scroll-stop

Frame 0 is the thumbnail in the Shorts feed. It must read muted in under 1 second.

1. **Open at medium, not wide.** Camera 1.6 to 2.4 m from the focal standee, fov 36 to 40, so the face and the gold object both read on a phone. The wide establishing shot comes later as a reset.
2. **The gold object is in frame and catching light on frame 0.** Fire its first glint sweep by 1.0 s (the gilded-hybrid skill allows 2.5 s; Shorts need it sooner).
3. **A reacting face on frame 0.** Start the focal character on the anomaly face, not neutral: `emoji_tracks(..., start={'mateo': 'surprised'})` or an emoji before the first word (😮 😱 😏 🤔).
4. **The camera is already moving on frame 0.** No settle, no fade-in, no black frame. A slow push-in or crane-down from frame 0.
5. **A prop in front** (counter, sacks, railing) at frame 0, per the staging rules.
6. **Hook text = the first caption chunk.** The captions show the first 1 to 3 spoken words from 0:00. Write the hook so its first 2 to 3 words carry the anomaly alone: "ONE BREAD ROLL", "FIFTY THOUSAND DOLLARS". "A SLEEPY BAKER" fails the mute test. Optional: a painted sign card in the set with 2 to 5 words (`painted_card`), kept in the hook-text band (section 5).
7. **Mute test.** Render a contact sheet of frames 0, 15, 45 and 90 at `HYB_SS=1`, captions burned, and look at it with no sound. A stranger must see what is wrong.

Hook line: 8 to 16 words, spoken by 3 s, at least 7 words said by 0:03. Paradox, proof-first or in-media-res. A true story may state its real outcome in the past tense as proof first, then tell it in the present. Never "stop scrolling", "wait till the end", a greeting or the series name.

## 4. Reset cadence with the kit

The gilded-hybrid camera always moves, but a slow continuous drift is not a reset. A reset is a change the eye notices.

| Reset | Kit hook | Use |
|---|---|---|
| Cut to a new shot | a new entry in `SHOTS` | the main reset; place it 3 frames before a line starts |
| Camera key turn inside a shot | a new key in the shot's list: a punch-in (fov down 4 to 6, or dolly 0.3 m closer), a crane, a reversal of drift | a reset without a cut |
| Emoji face change | an emoji before the word in `lines.json` | a reset on a medium or close shot only; hold at least 12 frames, ideally 1 s |
| Gold glint sweep | the scene's `sweeps` list | one per escalation fact, never more than one every 2 s |
| Focal glow pulse | `glowK` | on a money or proof fact |
| Prop or character entrance | `set_dynamic`, a standee sliding in | an escalation beat (the dealer, the collectors) |
| Doubter line | a quoted line with the standee's talking mouth | lock-in and mid-story |
| Sound cue | `whoosh` 0.22 s before a cut, `take_sting`, `shimmer`, `pluck`, `boom`, `coin_drop` | doubles a visual reset; alone it counts as a half reset |

- **Cadence:** a reset every 2 to 4 s; never a stretch over 4 s (DUMP over 5 s). Shots last 2 to 3 s in MICRO, 2 to 4 s in STANDARD and EXTENDED.
- **Escalation beat every 5 to 12 s:** new proof, a bigger number, a new character or a reversal, not just a new angle.
- **Do not stack** more than two resets within 0.5 s; they blur into one.
- **Standee limits:** reset with punch-ins, cranes and cuts, never an orbit past about 30 degrees around a standee. A view change (front to side) only on a cut.
- **One focus per beat:** one standee speaking or reacting, or the gold object, centred in the safe area.

## 5. Safe zones in pixels (1080x1920)

| Zone | Pixels | Keep out |
|---|---|---|
| Top bar | y 0 to 192 (10%) | captions, faces, the gold object, sign text |
| Bottom UI (handle, title, sound, Related Video chip) | y 1536 to 1920 (20%) | captions, faces, the gold object |
| Right rail (like, comment, share, remix) | x 918 to 1080 (15%) | captions, faces, the gold object |
| Left margin | x 0 to 64 (6%) | caption text (already set in `captions.py`) |
| **Caption band** | baseline y 1382 (`--pos 0.72`), letters about y 1290 to 1400 | keep faces and the gold object out of it so captions never cover them |
| **Focus band** | y 300 to 1250, x 100 to 880 | faces, hands with props, the gold object, reveals |
| Hook sign band (optional) | y 230 to 520 | a painted sign or title card, 2 to 5 words |

Never set captions below `--pos 0.74`. Captions are at most 3 words, one line, gold on the spoken word: keep the kit's captions; do not add a second caption layer.

## 6. Writing the script for the ear and the muted eye

- Sentences of 5 to 12 words on average; none over 16. The hook may run to 16.
- One idea per line in `lines.json`; one line is one beat and usually one shot.
- Active voice, 6th to 8th grade words ("use", "then", "proves").
- Show, don't over-narrate: the set and the standees carry the action; the narration carries the stakes, the irony, the number.
- A light joke or exaggerated comparison about every 10 s (from the gilded-hybrid story shape).
- Check facts a sharp viewer will comment on (gold is not magnetic; the timeline holds). A wrong fact reads as a mistake unless the line makes the joke plain.
- Two cheap word devices that suit Kokoro's even delivery: an expectation flip ("A normal person would slow down, but these guys think it's hilarious.") and one mirrored pair after the stake ("Luckily, ... / Unluckily, ..." with the same ending).
- Open the real reason with "You see," and an everyday question the viewer has lived ("Ever pushed a kid on a swing?"), then map it back onto the story in one line.
- No verbal recap, no "so basically", no "and then".

## 7. Duration modes mapped to the Gilded Hybrid story shape

Pick one mode per story. Never pad. Never stretch past 3:00.

**MICRO_MODE (15 to 35 s), loop default.** 4 to 8 shots, a reset every 2 to 3 s.
1. Hook (0 to 10%): the anomaly and the gold object, a reacting face.
2. Rapid proof (10 to 80%): one doubter line, two quick escalations, the narrator's question.
3. Payoff and loop (80 to 100%): twist plus callback, cut into frame 0.

**STANDARD_SHORT_MODE (36 to 60 s), the default.** 10 to 16 shots, a reset every 2 to 4 s.
1. Scroll-stop and stakes (0 to 8%): hook line.
2. Escalation and micro-context (8 to 45%): one context clause, the doubter line, escalations with time jumps and rising numbers.
3. Stake jump (45 to 60%): the biggest escalation (the highest offer, the scariest consequence), with a punch-in and a glow pulse; then the narrator asks the viewer's question.
4. Twist and payoff (60 to 100%): the twist lands at 60 to 78%, one plain explanation with an everyday comparison, then the ending.

This reconciles the universal playbook (reversal at 45 to 60%) with the user's other graders (turn near 70%): the stake jump sits at 45 to 60% and the twist at 60 to 78%.

**EXTENDED_SHORT_MODE (61 to 180 s).** Stacked mini-arcs of 25 to 40 s, each with a mini-payoff and an open question; a re-hook at 0:25 to 0:35 (a new set or a new character standee is the strongest Gilded reset); a major reversal at 45 to 55%; the final twist at 70 to 80%. Reuse sets from the set library: each new set costs a build.

## 8. Endings: pick exactly one

The Gilded closing dim, a music fade and the caption hold are all "the video is over" tells if they come after the words. Pick one ending:

**A. Seamless loop (default for MICRO and standalone Shorts).**
- The last line runs grammatically into the first: end "...and he checks every coin, because" into "One warm bread roll just bought a solid gold key."
- `tail` 0.1 to 0.2. No closing dim. A gold glint on the last word is allowed.
- Music does not fade: `master(..., music_end=total + 1)`.
- The last shot's final camera key equals the first shot's first key (same `eye`, `target`, `fov`), with the gold object, the standees and the faces in their frame-0 state, so the cut back is invisible.
- The checker's loop-seam line compares the first and last frame brightness.

**B. Bridge (only when a Part 2 or a linked long video exists).**
- Pay the Short's promise first, then one line of 1 to 3 s: "That solved the key. It didn't solve the vault. The full story is in the related video." Set Related Video in Studio.
- No dim, `tail` 0.1 to 0.25.

**C. Callback button with the closing glow (the Gilded signature).**
- Use only when a loop would bend the wording. The last line calls back to the hook.
- The dim starts under the final 2 to 4 words (at least 0.6 s before the last word ends) and the glow peaks on the final word; the cut lands within 0.3 s. Never a dim, a fade or a held frame after the words.
- Expect lower APV than a loop; prefer A for cold discovery.

**D. Ironic payoff (true stories and "why" stories).**
- The last line states what still holds today because of the story, as an irony against the hook, and the video ends on its last word.
- `tail` 0.1 to 0.2, no dim, no held frame. Where the wording allows, end it on "because" and loop into the hook (ending A) instead.

Never: "follow for more", "like and subscribe", "so yeah", a recap, a slowed last line.

## 9. Packaging limits

- **3 titles** under 50 characters (30 to 45 best): curiosity, contradiction, stakes. No jargon, no "Part 1", no spoiler of the twist.
- **Cover frame:** a frame from the final render with the gold object, one readable reacting face and a caption or sign, all inside the focus band. Pick it from the contact sheet; never a dimmed frame.
- **0:00 to 0:03 alignment check:** frame-0 visual, first spoken line and first caption chunk say the same thing.
- **Ending line** written out exactly (loop seam, bridge line or callback).
- **0 to 3 hashtags**, one plain description sentence in the viewer's search words.
- **One pinned comment** that asks a choice or prediction tied to the twist ("Would you have sold it for fifty thousand on Friday?").
- **Disclosure:** stylised paper-cut animation needs no altered-content label (see youtube-readiness-grader).

## 10. READY or DUMP

Run the checker on every story before and after the render. It reads the kit's own files and measures; it never edits. The checker script (`shorts_check.py`) comes in the gilded-hybrid-shorts.skill package; if it isn't where you work, grade the same checks by hand from `words.json`, the scene and the render.

```
python <this skill>/scripts/shorts_check.py stories/<name> --kit . \
    --cuts <the scene's CUTS frames> --cues <glint, entrance and sting seconds> \
    --turn <seconds the twist line starts> --ending loop|bridge|button \
    --video out/<name>_9x16.mp4
```

| Check | READY | DUMP | Measured by |
|---|---|---|---|
| Length | 15 s to 3:00, one mode | under 15 s or over 3:00 | checker: Length |
| First syllable | by 0.10 s | after 0.20 s | checker, from `words.json` |
| Pace | 170 to 200 WPM | under 155 or over 215 | checker: Pace |
| Rushed lines | none over 260 WPM | three or more | checker: Rushed lines |
| Sentences | average 12 or fewer words, none over 16 | average over 14 | checker: Sentence length |
| Dead air | no pause over 0.5 s; at most two of 0.3 to 0.5 s before the twist | any pause over 0.5 s | checker: Dead air |
| Hook | 7 or more words by 0:03; first caption chunk reads alone | premise not said by 0:03 | checker: Hook, First captions, plus the mute sheet |
| Reset cadence | no stretch over 4 s | any stretch over 5 s | checker: Reset cadence (cuts, faces, cues) |
| Twist position | 60 to 78% | outside 45 to 82% | checker: Twist position |
| Tail | 0.30 s or less | over 0.6 s | checker: Tail |
| Frame | 1080x1920, 30 fps, video length equals voice | anything else | checker with `--video` |
| Frame 1 | lit (luma 60 or more), moving, gold in frame | black, fade-in, wide static | checker: Frame 1 lit, plus the sheet |
| Brightness | lowest 105 by day (90 at night), apart from a button dim | below the floor | checker: Brightness (signalstats) |
| Loudness | -14 LUFS (within 1), true peak at or under -1 dB | outside | checker: Loudness (ebur128) |
| Loop seam | last frame matches first in light and camera | dimmed or different framing | checker: Loop seam light, plus by eye |
| Safe zones | captions, faces and gold inside the focus and caption bands | any under the right rail or bottom UI | by eye on the sheet |
| Faces | each change held 12 frames or more, on a medium or close shot | changes on wide shots where faces don't read | `python $GCC_KIT/gcc/emoji.py lines.json words.json`, plus by eye |

**Verdict:** READY, or DUMP with the failing checks and the fix for each.

### After publishing (operational benchmarks, not YouTube thresholds)

| Metric | READY | DUMP | First Gilded Hybrid fix |
|---|---|---|---|
| Viewed vs swiped (60 s or less) | 75 to 80% or more | under 65% | frame 0: open medium, face reacting, gold glint by 1 s, sharper first caption chunk |
| Viewed vs swiped (61 to 180 s) | 70 to 75% or more | under 60% | same |
| APV, MICRO | 100 to 120% or more | under 85% | build the loop seam (ending A), cut lines |
| APV, STANDARD | 80 to 95% or more | under 65% | more cuts and punch-ins, sharpen the stake jump |
| APV, EXTENDED | 65 to 75% or more | under 50% | re-hook at 0:25 to 0:35 with a new set or standee |

Check Studio at 6 to 12 hours, 48 hours and 7 days; don't delete early.
- **Drop at 0:03 to 0:08:** the second line is setup; cut to the doubter line.
- **Slow bleed in the middle:** a shot over 4 s or a face change on a wide shot; add punch-ins and cuts.
- **Cliff in the last 15%:** a dim, a fade, a held frame or a slow last line; rebuild as ending A.
- **A spike over 100%:** note which glint, face or seam caused it and reuse it.