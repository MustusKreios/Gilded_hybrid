# Working in the Gilded Hybrid starter kit

This kit makes animated videos in the Gilded Hybrid style: real 3D sets and props in the
Gilded palette (painted textures, modelled light, ink lines, white lead, paper grain, gold leaf), with flat 2D Gilded cutout
characters standing in them as front-facing paper standees. Every video is a vertical short (9:16). It holds no story, characters, niche or language. Do not add
any to `engine/`, `hybrid/` or `style/`.

## When to use the hybrid look
- When the prompt says "gilded hybrid style", build the scene with `hybrid/` (3D set + standees).
- Story, niche (comedy skit, family drama, sympathy story, folklore, satire...), language (Tagalog, Taglish,
  English) and narrator come from the user's prompt. Format is short form only: 1080x1920 (9:16), 30 fps,
  for Shorts, TikTok and Reels, within 3 minutes; the prompt or project picks the exact length. No 16:9.

## Read first
- `skills/gilded-hybrid.md` (also loaded as the gilded-hybrid skill) for the look and the staging rules.
- `.claude/skills/gilded-hybrid-shorts/` for hooks, pace, safe zones, endings and the READY/DUMP grade, and
  `.claude/skills/gilded-hybrid-scriptwriter/` to turn a raw story into a graded script and shot plan.
- `style/DEFINED_SETS.md` for how the sets get their detail (painted textures, props, contact shading, depth).
- `style/STYLE.md` and `style/style.json` for the palette; `style/HYBRID_NOTE.md` for the hybrid breakdown.
- `skills/scene-craft.md`, `skills/character-acting.md`, `skills/storyboard-sync.md`,
  `skills/voice-and-captions.md`, `skills/sound-mix.md`; `skills/storybook-vfx.md` only for magic or effects.
- `stories/gold_coin_sample/` (voice, sound and captions) or `stories/sari_sari_demo/` (picture only) as the template for a new story;
  `stories/emoji_faces_test/` shows faces set by emojis in the lines.

## Rules
0. Story and narration follow the "Story and narration" section of the gilded-hybrid skill
   (hook in the first 3 s, mock, escalate, twist, plain explanation, last line calls back to the hook).
1. A new story lives in `stories/<name>/` (copy the demo). Do not edit `engine/` or `hybrid/` to make one
   story work; if a change helps every story, make it general and say so.
2. Every frame is drawn from the frame number only (no state carried between frames, no unseeded randomness).
3. Staging: props in front of the characters' legs, the camera always moving, never more than about 30
   degrees around a standee (cut instead), characters face the camera (front view by default;
   `view='side'` only for a true profile shot).
4. The voice is the clock: make the voice first (`python -m hybrid.voice_kokoro stories/<name>`, or the project's own narrator),
   then build lines and mouths from `voice.json` and `words.json`.
5. Render a contact sheet at HYB_SS=1 and check it before any full render.
5b. Faces by emoji: write an emoji just before the word where a face should change, in `lines.json`
   (😵‍💫 dizzy, 😱 shocked, 😂 laughing ... the map is in `engine/gcc/emoji.py` and `skills/character-acting.md`).
   In the scene use `emoji_tracks(lines.json, words.json)`; never let an emoji reach the voice or captions.
6. Captions: gold word captions by default (`python -m hybrid.captions`), language exactly as written, inside the safe area.
7. Sound: `stories/<name>/sound.py` with `hybrid/sound.py`; -14 LUFS, true peak -1 dB, voice on top, effects and ambience under it, no background music unless the story asks for it.
7b. Sets: build them from `hybrid/props.py`, give every material a painted `pattern`, and keep the default
   modelled light (`set_look()`); use `HYB_PAINT=strict` only when a project asks for the flat two-value look.
8. Paid services (voice, sound, image generation, Modal GPUs) spend the user's credits: list what you
   would run and ask before running it.

## Commands (Windows: `python`; Mac/Linux: `python3`)
```
python tools/check_setup.py
python stories/<name>/scene.py sheet out/sheet.png
python stories/<name>/scene.py stills out/stills 0 45 90
python -m hybrid.voice_kokoro stories/<name>
python stories/<name>/scene.py video out/<name>_silent.mp4
python stories/<name>/sound.py out/<name>_mix.wav
python -m hybrid.captions out/<name>_silent.mp4 stories/<name>/words.json out/<name>_9x16.mp4 --audio out/<name>_mix.wav
```
Kokoro's two model files go in `models/kokoro/` (README step 6); the voice is free and offline.
