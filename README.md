# Gilded Hybrid

3D painted sets with flat 2D Gilded characters facing the camera, for any story, niche and language.
Short-form vertical video only: 1080x1920 (9:16), 30 fps, for Shorts, TikTok and Reels, within 3 minutes.

Everything renders in Python with OpenGL (moderngl): no Blender, no browser. It runs headless on a CPU,
on Windows, macOS and Linux, and on cloud GPUs such as Modal.

![Candy Coin, old kit and defined sets](docs/candy_coin_before_after.jpg)

## Set up (once)

1. Clone the repository and open a terminal in it:
   ```
   git clone <this repository's URL> gilded_hybrid
   cd gilded_hybrid
   ```
2. Install Python 3.11 or newer (on Windows from python.org, ticking "Add python.exe to PATH").
3. Install FFmpeg with the subtitles filter (libass), needed for the captions:
   - Windows: `winget install Gyan.FFmpeg`, then reopen the terminal.
   - macOS: `brew install ffmpeg`
   - Linux: `sudo apt install ffmpeg`
4. Linux without a screen (servers, Modal, WSL) also needs EGL for headless OpenGL:
   `sudo apt install libegl1 libegl-mesa0 libgl1-mesa-dri`
5. Install the Python packages:
   ```
   python -m pip install -r requirements.txt
   ```
   If `pycairo` fails, run `python -m pip install --upgrade pip` and try again.
   (On macOS and Linux, use `python3` wherever this page says `python`.)
6. Download the two Kokoro voice model files (about 330 MB, not in the repository) into `models/kokoro/`:
   ```
   curl -L -o models/kokoro/kokoro-v1.0.onnx https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.1/kokoro-v1.0.onnx
   curl -L -o models/kokoro/voices-v1.0.bin https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.1/voices-v1.0.bin
   ```
   On Windows PowerShell, write `curl.exe` and use backslashes in the paths. To keep the files somewhere
   else, set `KOKORO_DIR` to that folder. You only need them to make new voices: the examples ship with
   their voice files.
7. Optional fonts for titles: install the .ttf files in `fonts/imfellenglish` and `fonts/uncialantiqua`.
   The caption font (Inter Black, `fonts/inter`) needs no install.
8. Check the setup; every line should say ok (scipy is optional):
   ```
   python tools/check_setup.py
   ```

## First render

The 6-second sari-sari demo (picture and captions, no sound):
```
python stories/sari_sari_demo/scene.py sheet out/sheet.png
python stories/sari_sari_demo/scene.py video out/sari_silent.mp4
python stories/sari_sari_demo/scene.py words out/sari_words.json
python -m hybrid.captions out/sari_silent.mp4 out/sari_words.json out/sari_sari_9x16.mp4
```

The full pipeline with The Candy Coin (29 s, voice, sound and gold word captions):
```
python stories/gold_coin_sample/scene.py video out/candy_coin_silent.mp4
python stories/gold_coin_sample/sound.py out/candy_coin_mix.wav
python -m hybrid.captions out/candy_coin_silent.mp4 stories/gold_coin_sample/words.json out/candy_coin_9x16.mp4 --audio out/candy_coin_mix.wav
```

Emoji faces and the dizzy face (11 s):
```
python stories/emoji_faces_test/scene.py video out/emoji_silent.mp4
python stories/emoji_faces_test/sound.py out/emoji_mix.wav
python -m hybrid.captions out/emoji_silent.mp4 stories/emoji_faces_test/words.json out/emoji_faces_9x16.mp4 --audio out/emoji_mix.wav
```

On a CPU a 1080x1920 frame takes about 1.5 s, so The Candy Coin takes about 20 minutes. Render a contact
sheet first (`scene.py sheet`, or `HYB_SS=1` for a quick draft) and check it before a full render.
Renders go to `out/`, which git ignores.

## How a video is made
1. **Voice:** write the lines in `stories/<name>/lines.json`, then `python -m hybrid.voice_kokoro stories/<name>`.
   It writes `voice.wav`, `voice.json` (line times) and `words.json` (each word's start and end).
   Kokoro reads English well and has no Tagalog voice; for Tagalog narration use your own voice
   recording and keep the same file names.
2. **Picture:** `python stories/<name>/scene.py video out/<name>_silent.mp4`. Mouths move on the voice timings.
3. **Sound:** `python stories/<name>/sound.py out/<name>_mix.wav` places sound effects from `hybrid/sound.py`,
   adds ambience and effects under the voice (no music bed by default), and masters to -14 LUFS.
4. **Captions:** `python -m hybrid.captions <silent.mp4> <words.json> <final.mp4> --audio <mix.wav>`
   burns the gold word-by-word captions and joins the sound.

## Faces by emoji
Put an emoji in a line of `lines.json`, just before the word where the face should change:
```
{"who": "narr", "text": "🤔 Nena watched it go round. 😮 And round. 😵‍💫 Too late.", "face": "nena"}
```
The emoji is taken out before the voice is made and never shows in the captions. The face lands on the
start of the next spoken word. `"face"` on the line (or at the top of `lines.json`) says whose face it
is; a line a character speaks sets that character's face; `@boy😂` sets one other character's face for
that emoji only. In the scene, `FACES = emoji_tracks(lines.json, words.json)` and then
`perform(f, 'listen', FACES['nena'], ...)`; an emoji also works anywhere a face name does,
`act(f, '😱')`. Print the beats with `python engine/gcc/emoji.py stories/<name>/lines.json stories/<name>/words.json`.

| Happy and warm | Sad and hurt | Angry | Shock and fear | Thinking and cool | Strong | Dizzy |
|---|---|---|---|---|---|---|
| 🙂 happy, 😄 joy, 😂 laughing, 🥰 loving, 😌 relieved, 😊 proud | 😢 sad, 😭 crying, 🥺 pleading, 😣 hurt, 😔 guilty | 😠 angry, 😤 annoyed, 🤢 disgusted | 😮 surprised, 😱 shocked, 😨 afraid, 😰 nervous, 😳 embarrassed, 😧 dread | 🤔 thinking, 😏 sly, 😼 smug, 😐 deadpan, 😶 neutral, 😴 tired | 💪 determined, 🤩 awe | 😵‍💫 dizzy |

**Dizzy** (😵‍💫, or the face name `dizzy`): spiral eyes that turn slowly and still blink, a slack mouth and
a slow head circle. By hand: the pose key `dizzy` (0..1) draws the spiral eyes, `acting.wobble(f)` the head circle.

## Sets
Sets are built in code from `hybrid/props.py` (shelf units with goods, jars, cans, bottles, sachet strips,
hanging bags, crates, sacks, stools, plants, clock, fan, cables, power pole, corrugated roofs) and painted
with textures per material (`Mat(fill, shade, pattern='planks')`). The renderer adds contact shading, a
contact shadow under each character, depth haze and depth of field on close shots.
Modelled light is the default; set `HYB_PAINT=strict` for the flat two-value Gilded look.
See `style/DEFINED_SETS.md`.

## Using it with Claude Code
Open the folder in Claude Code and ask, for example: "Make a 30-second story in gilded hybrid style."
Claude reads `CLAUDE.md` and the three skills in `.claude/skills/`:
- `gilded-hybrid`: the look, staging, faces and build steps.
- `gilded-hybrid-shorts`: hooks, pace, safe zones, endings and the READY/DUMP grade, with a checker script.
- `gilded-hybrid-scriptwriter`: turns a raw story into a graded script, shot plan and packaging, then runs the build.

## Rendering on Modal (optional)
The renderer needs no display, so it runs on a Modal GPU container as it is: an image with FFmpeg,
`libegl1 libegl-mesa0 libgl1-mesa-dri` and `requirements.txt`, this folder mounted, and the same commands.
`HYB_GL_BACKEND=egl` forces the headless context if the default one fails. Modal is a paid service.

## Troubleshooting
- `libEGL.so not loaded` or no OpenGL context on Linux: install the EGL packages in step 4.
- On Windows the default OpenGL context is tried first; set `HYB_GL_BACKEND=egl` or `default` to force one.
- Captions missing: your FFmpeg lacks the subtitles filter (libass). The Windows winget build has it.

## What's inside
- `hybrid/` the 3D set painter (`gl3d.py`), set dressing (`props.py`), standees (`standee.py`), the front-view
  character drawing (`front.py`), the Kokoro voice step (`voice_kokoro.py`, `kokoro_words.py`), gold word
  captions (`captions.py`) and the sound kit and mixer (`sound.py`)
- `engine/gcc/` the 2D cutout characters, acting, talking mouths and the emoji face map (`emoji.py`)
- `stories/` the three examples; copy one to `stories/<name>/` to start a new story
- `.claude/skills/` the three skills; `skills/` how-to notes (scene craft, acting, voice and captions, sound, VFX)
- `style/` palette and style rules; `fonts/` the fonts; `models/kokoro/` where the voice model files go
- `docs/` comparison sheets of the old and new sets
- `tools/check_setup.py` the setup check
- `tools/short_qa.py` frame check of a finished short (loudness, black, frozen and popping frames, contact sheets)

Third-party fonts and models keep their own licences: see `THIRD_PARTY_NOTICES.md`.
