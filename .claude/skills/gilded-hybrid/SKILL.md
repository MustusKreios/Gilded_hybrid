---
name: "gilded-hybrid"
description: "Gilded Hybrid style: 3D painted sets and props with flat 2D Gilded cutout characters as front-facing standees, short-form 9:16 only, with Kokoro voice, sound mix and gold word captions. Use only when the prompt says \"gilded hybrid style\"."
---

# Gilded Hybrid

Gilded Hybrid keeps the Gilded Illumination look and changes one thing: the world around the characters is a real 3D set, painted to the same rules, so the camera can move through it. The characters stay flat 2D cutouts, and they face the camera, as the stickman format does.

The skill is story-free and niche-free. It sets only the look and the staging. Story, niche (comedy skit, family drama, folklore, tech satire, anything), language and narrator come from the user's prompt or the project's own instructions. The format is fixed: short-form vertical only (see Format).

## When to use it

- Only when the user's prompt contains "gilded hybrid style" (or "gilded hybrid"). Say in the pitch that the story uses Gilded Hybrid.
- Never switch a story to Gilded Hybrid on your own.
- If the project has its own blueprint or channel rules (narrator, title card, caption style, approval stops), those still hold. This skill only adds the 3D layer.
- If the project has a Gilded style file (STYLE.md or style.json), use its palette. Otherwise use the starter kit's style/STYLE.md and style.json.

## Format: short form only

- Every video made with this skill is a vertical short: 1080x1920, 9:16, 30 fps, for YouTube Shorts, TikTok and Reels.
- Keep it within 3 minutes. The project or the prompt picks the exact length under that.
- Never make a 16:9 or long-form version with this skill. If someone asks for one, say that Gilded Hybrid is short-form only, and ask whether to use another style for it.
- Compose for the tall frame: favour vertical camera moves, and keep faces, the gold object and captions in the centre safe area.

## The look (what changes from Gilded Illumination)

| Part | Gilded Hybrid rule |
|---|---|
| Characters | The same Gilded cutout figures, drawn each frame with their acting, blinks and talking mouth, stood in the set as camera-facing paper standees. By default they are drawn in front view: both eyes, a centred nose and mouth, a symmetric body, facing the viewer. The classic Gilded side view stays available as an option. They keep their own ink, rim shade, white lead and grain. |
| Sets and props | Real 3D models in the palette with painted texture on every surface (planks, boards, blocks, tiles, corrugated metal, plaster, labels) and packed set dressing from `hybrid/props.py`. Modelled light by default: a soft terminator, sky and ground fill and contact shading where surfaces meet. The strict two-value cut (one fill, one shade, hard edge) stays available with `HYB_PAINT=strict`. |
| Ink | Ink lines on every silhouette, fold and object boundary of the 3D set (about 2.5 to 3 px at 1080 wide). |
| White lead | A thin white-lead stroke beside the ink on lit faces. |
| Paper grain | Fixed to each 3D surface, so it never swims when the camera moves. |
| Gold | Gold leaf (squares, seams, red bole specks, one sweeping glint) only on one focal object the story chooses, if it has one. It shines only when light crosses it. |
| Lamp light | Warm light from a practical lamp with a soft falloff (hard paper rings in strict mode), kept inside its room. |
| Depth | A soft contact shadow under each standee's feet, haze toward the back of the set, and depth of field on close and medium shots (`auto_dof`). |
| Sun shadows | Real shadows with a hard edge. Standees cast and receive them as flat shapes. |
| Sky and far town | Painted flat on a card far behind the set (cut-paper clouds, far rooftops, palms). |
| Captions | Gold word captions by default (`hybrid/captions.py`): bold Inter Black, white with a dark outline, one to three words at a time, the word being spoken turned gold and a little bigger, at about 72% height inside the centre safe area. The kit's vellum speech scroll is an option (`HYB_CAPTIONS=scroll`). A project's own caption style wins. |
| Closing beat | Optional: the set dims to the focal object, which glows once. Use the project's own ending if it has one. |

## Staging rules (from the 2.5D stickman format)

1. **Props in front of characters.** Put a counter, cart, railing, plants or a table between the camera and the characters' legs or hips. This overlap is what makes flat figures feel inside the place, and it hides the standees' feet.
2. **The camera always moves.** One continuous move per scene: crane down, push in, arc a little, settle on the gold object. Something new enters the frame about every second.
3. **Keep the camera in front of the characters.** Standees always face the camera, so stay within about 30 degrees either side of their front. For a bigger angle change, cut.
4. **Characters face the camera.** Front view is the default (`Standee(look, height_m)`, or `view='front'`). `face=+1` or `-1` picks which arm gestures and which way the eyes glance, so two characters talking still read toward each other. A walk reads from the front: the figure slides while its feet lift in turn. Use `view='side'` only when a shot needs a true profile, and change between views on a cut.
5. **Scale.** A child about 1.2 m, an adult about 1.55 to 1.7 m, in a set built in metres.
6. **Brightness.** Daylight or practical lights only. Check mean luma at 105 or more for day scenes (90 at night), apart from the closing dim.

## Faces and emoji

Characters act with their faces: pick a face for each beat, and change it on the word where the line turns. Any face can be written as an emoji, in code or right in the script.

| Group | Emoji and face |
|-------|----------------|
| Happy and warm | 🙂 happy, 😄 joy, 😂 laughing, 🥰 loving, 😌 relieved, 😊 proud |
| Sad and hurt | 😢 sad, 😭 crying, 🥺 pleading, 😣 hurt, 😔 guilty |
| Angry | 😠 angry, 😤 annoyed, 🤢 disgusted |
| Shock and fear | 😮 surprised, 😱 shocked, 😨 afraid, 😰 nervous, 😳 embarrassed, 😧 dread |
| Thinking and cool | 🤔 thinking, 😏 sly, 😼 smug, 😐 deadpan, 😶 neutral, 😴 tired |
| Strong | 💪 determined, 🤩 awe |
| Dizzy | 😵‍💫 dizzy: spiral eyes that turn slowly (and still blink), a slack mouth and a slow head circle |

- **In the script.** Put the emoji in `lines.json` just before the word where the face should change: `"🤔 Nena watched it go round. 😮 And round. 😵‍💫 Too late."` The voice step takes emojis out before Kokoro speaks, so they never reach the voice, `words.json` or the captions. The face lands on the start of the next spoken word; an emoji at the end of a line lands when the last word ends.
- **Whose face.** `@boy😂` names the character for that one emoji; otherwise the line's `"face"` key; otherwise the speaker, when a character says the line; otherwise `"face"` at the top of `lines.json`.
- **In the scene.** `FACES = emoji_tracks(lines_json, words_json, start={'boy': 'happy'})` (from `gcc.emoji`), then `perform(f, intent, FACES['nena'], ...)`. Each change eases in over 6 frames and finishes on the word; a face held under 12 frames gives way to the next. An emoji also works anywhere a face name does: `act(f, '😱')`.
- **Dizzy by hand.** The pose key `dizzy` (0..1) draws the spiral eyes on the front and side views; `acting.wobble(f, k)` gives the head circle. Hold dizzy about 1 s or more, in a medium or close shot, so the spirals read on a phone.
- The map lives in `engine/gcc/emoji.py`; check a story's beats with `python engine/gcc/emoji.py stories/<name>/lines.json stories/<name>/words.json`. `stories/emoji_faces_test/` shows emoji faces and dizzy end to end.

## Story and narration (from the 2.5D stickman format)

To turn a raw story into a graded script and shot plan, use gilded-hybrid-scriptwriter first.

These are general patterns from studying how viral 2.5D stickman Shorts tell a story. Write every story fresh: never copy another channel's lines, titles or story ideas. The project's own rules win wherever they differ (narrator rules, language, beat timing, loops, endings, approval stops), and this section changes neither the Gilded colours nor the project's pacing.

- **Hook (first sentence, about 3 s, 8 to 20 words).** An absurd action, a paradox, a rule or legend, or a direct "you" challenge. It is already happening on screen in the first frame, with a second visual beat (a reveal, an impact or the gold glint) by about 2.5 s. No greeting, date or setup before it.
- **Shape.** Hook, then one short context line (or straight into the story), then doubters mock it in short quoted lines, then it escalates about three times with time phrases moving it on ("weeks later", "the next morning"), then the narrator asks the question the viewer is thinking, then the twist or payoff, often ironic and landing on the doubter, then one plain explanation with an everyday comparison, then a short closing image.
- **Narrator.** One storyteller with energy, telling it like a story to a friend. Present tense for the action and "you" to pull the viewer in. Concrete numbers (distances, times, amounts) make it feel real. At most one character name, no titles or dates.
- **Rhythm.** Short sentences with brisk, melodic delivery and pauses under half a second. The rhythm comes from short lines, not from silence. A light joke or exaggerated comparison about every 10 seconds.
- **Dialogue.** Characters speak only in one short quoted line at a time inside the narration, mostly the doubter. Give the speaking standee its talking mouth on that line. If the project is narrator-only, keep it that way: the narrator reads the line, or it goes on screen as text.
- **Ending.** The last line is the biggest reveal and calls back to the hook. No moral, no call to action, no outro: the video ends within about half a second of the last word. The stickman format itself doesn't use a seamless loop; if the project asks for one, its loop rule wins.

## How to build a shot

The renderer is Python with OpenGL (moderngl) and runs headless on Modal GPUs or a CPU. No Blender, no browser. The code is not inside this saved skill file: it comes in the Gilded Hybrid starter kit (or the gilded-hybrid.skill package, where the same files sit under scripts/). If the code is missing where you work, ask the user to add the starter kit rather than writing a new renderer, so the look stays the same.

Files in this kit:
- `hybrid/gl3d.py`: the 3D painter. `Builder` makes the set from boxes, cylinders and spheres with `Mat(fill, shade, kind, pattern)` pigments (`KIND_GOLD` for the gold object, `KIND_EMISSIVE` for bulbs; `pattern` is a painted texture such as `planks`, `boards`, `blocks`, `tiles` or `corrugated`). `Renderer(w, h, ss=2)` with `load_set`, `set_dynamic` (moving props) and `render(cam, cards, light, look)`; `set_look()` picks modelled or strict light and `auto_dof(eye, target)` sets the depth of field for the shot.
- `hybrid/props.py`: reusable set dressing (shelf units filled with goods, jars, cans, bottles, sachet strips, hanging bags, crates, sacks, stools, plants, wall clock, fan, cables, power pole, corrugated roofs). Build every set from these so it never reads empty.
- `hybrid/standee.py`: `Standee(look, height_m, view='front')` turns a Gilded cutout figure (drawn by `engine/gcc`) into a camera-facing card; `card(f, pose, feet_world, eye, face)` returns the card and the figure's hand, head and mouth points in world space. `painted_card(w, h, paint)` makes sky and sign cards.
- `hybrid/front.py`: the front-view drawing of the cutout figure (`figure_front`). It takes the same pose keys as the side-view rig and returns the same hand, head and mouth points.
- `hybrid/voice_kokoro.py`: the narration step with Kokoro TTS (offline, kokoro-onnx). Reads `stories/<name>/lines.json` and writes `voice.wav`, `voice.json` (line times) and `words.json` (each word's start and end, taken from Kokoro's own phoneme timings). `hybrid/kokoro_words.py` does the word timing.
- `hybrid/captions.py`: the gold word captions. Groups `words.json` into chunks of one to three words that fit one line, writes an ASS subtitle file and burns it with ffmpeg; `--audio mix.wav` joins the sound in the same pass.
- `hybrid/sound.py`: the sound kit and mixer, made from numbers (coin, tick, shimmer, whoosh, sting, pluck, boom, crinkle, bird chirp, street ambience, a warm music bed). `master(...)` ducks the music under the voice and masters to -14 LUFS with a true-peak limiter at -2 dB; the captions step checks the encoded mp4 stays at or under -1 dB.
- `engine/gcc/`: the 2D cutout engine (character rig, acting, talking mouths, scroll, paper grain, gold leaf).
- `stories/sari_sari_demo/scene.py`: a 6-second 9:16 example (picture only) with front-facing characters and a fully dressed store set; its gold word captions come from the dialogue timing (`scene.py words`).
- `stories/gold_coin_sample/`: The Candy Coin, a 29-second example with Kokoro narration, two quoted character lines, sound and gold word captions (`lines.json`, `scene.py`, `sound.py`, `voice.*`, `words.json`). Copy either example to `stories/<name>/` as the starting point for a new story.
- `style/HYBRID_NOTE.md`: the full breakdown, trade-offs and test results.

Steps:
1. Build the set in metres, y up, camera looking toward -z. Use the palette from the style file. Give each surface a fill and let `Mat` derive the shade, or set the shade yourself.
2. Mark the one gold object as `KIND_GOLD` and pass its centre and radius as `coinC` and `coinR` in `look` if it has a stamped ring.
3. Cast each character as a `Standee` with the project's own character looks.
4. Set the sun (`light.dir`), the lamp (`lampPos`, `lampK`, `lampCol` and the lamp's room as `lampBoxA0/A1`, `lampBoxB0/B1`), and camera keys per frame.
5. Render stills or a contact sheet first at `HYB_SS=1`, check framing and brightness, then render the shot at `ss=2` and encode with ffmpeg (libx264, yuv420p, crf 17).

## Voice, sound and captions

The voice is the clock: record it first, then build the picture, sound and captions on its timings.

1. **Voice.** Write the lines in `stories/<name>/lines.json` (`voice`, `speed`, `lines` with `who`, `text` and `gap`), then run `python -m hybrid.voice_kokoro stories/<name>`. Emoji faces can go right in the lines (see Faces and emoji). Kokoro runs offline and costs nothing, but it reads English and has no Tagalog voice. If the project has its own narrator or voice service, use that and keep the same file names (`voice.wav`, `voice.json`, `words.json`); a paid voice still needs the user's yes first.
2. **Mouths.** A character's mouth moves only on its own quoted line, timed from `voice.json`. The narrator has no mouth.
3. **Picture.** `python stories/<name>/scene.py video out/<name>_silent.mp4`.
4. **Sound.** `stories/<name>/sound.py` places cues from `hybrid/sound.py` on the frames where things happen (a coin drop on the drop, a whoosh 0.2 s before a cut, a sting on the twist), then calls `master(...)`: street ambience, a music bed about 8 dB under the voice that ducks while it speaks and fades on the closing beat, and the whole mix at -14 LUFS. Run `python stories/<name>/sound.py out/<name>_mix.wav`.
5. **Captions.** `python -m hybrid.captions out/<name>_silent.mp4 stories/<name>/words.json out/<name>_9x16.mp4 --audio out/<name>_mix.wav` burns the gold word captions and joins the sound. Captions keep the language exactly as written.

Setup and commands: see README.md. In short:
```
python tools/check_setup.py
python stories/sari_sari_demo/scene.py sheet out/sheet.png
python stories/gold_coin_sample/scene.py video out/candy_coin_silent.mp4
python stories/gold_coin_sample/sound.py out/candy_coin_mix.wav
python -m hybrid.captions out/candy_coin_silent.mp4 stories/gold_coin_sample/words.json out/candy_coin_9x16.mp4 --audio out/candy_coin_mix.wav
```
Kokoro needs two model files (about 330 MB) in `models/kokoro/` or in the folder `KOKORO_DIR` names; README step 6 has the download.
If the project draws its characters with its own rig, change the `figure_front(...)` (or `figure(...)`) call in `hybrid/standee.py` to that rig's draw function; the rest stays the same. The examples are only demos: replace their set, cast, lines, sounds and camera keys for each new story.

## Checks before a shot is done

- The video is 1080x1920 (9:16) and within 3 minutes.
- The hook is said and shown in the first 3 seconds, and the last line calls back to it.
- Characters face the camera (front view) unless a shot needs a profile.
- Faces change on the words the script marks (emoji beats), each held at least 12 frames, and no emoji shows in the captions or is read by the voice.
- Feet or hips hidden behind a prop in most shots.
- No shot where the camera swings more than about 30 degrees around a standee.
- Gold appears only on the focal object, titles and one focal light.
- Ink lines are on the 3D set too, not only on the characters.
- Surfaces carry painted texture and the set is dressed (packed shelves, props in front), so no wall or counter reads as one flat colour.
- Captions and faces sit inside the centre safe area (clear of the top 10%, the bottom 20% and the right 15%).
- Each caption word turns gold as it is said (word starts land within about 0.05 s of the voice).
- The mix measures -14 LUFS with true peak at or under -1 dB (`ffmpeg -af ebur128=peak=true`), the voice sits on top and the music is audible under it.
- Mean luma meets the floor, measured with ffmpeg `signalstats`.

## Pitfalls

- moderngl depth textures compare by default; keep `compare_func = ''` on the shadow map and depth buffer (already set in `gl3d.py`), or every surface renders in shade.
- Two boxes that share a face flicker and draw broken ink. Leave a millimetre gap or make one smaller.
- Glossy highlights or plain untextured boxes make it look like generic 3D. Give every surface a painted pattern and dress the set with props.
- The detailed sets take about twice the render time of the old flat sets (about 1.5 s a frame on a CPU).
- Wide orbits around a standee show that it is flat.
- Captions need an FFmpeg with the subtitles filter (libass); the Windows winget build has it.
- Kokoro word timings come from its phonemes; when it runs two words together, `kokoro_words.py` splits the time by each word's sounds. Check a fast line by eye on the contact sheet.