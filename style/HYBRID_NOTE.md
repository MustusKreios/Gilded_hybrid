# Gilded Illumination, hybrid: 3D sets with 2D characters

A test for Teka Lang, made December 16, 2026. Nothing in the Teka Lang project or its skills was changed.

- Test clip: `renders/sari_sari_hybrid_test.mp4` (6 s, 1080x1920, 30 fps, silent)
- Contact sheet: `renders/contact_sheet.png`
- Code: `hybrid/gl3d.py` (3D painter), `hybrid/standee.py` (2D characters as standees), `tests/sari_sari/scene.py` (the test scene)

## 1. What RicksClips3000 does

Ricks Clips (Shorts only; top videos 18M to 36M views) puts flat 2D stick people inside fully lit 3D sets.
From the channel's thumbnails and a breakdown of the format (YouMind, self-reported numbers):

- The set is 3D with soft painterly light, warm lamps, light shafts and some depth of field. It carries the realism.
- The characters are flat: big round white heads, bold black outlines, flat colour clothes, no lighting on faces.
- Props stand in front of the characters (carts, counters, grass, rocks). This overlap is what makes the flat people feel inside the 3D place.
- The camera moves almost all the time (about 83% of frames), usually one long move with few hard cuts; something new appears about every second.
- Captions are one or two bold words at a time near the middle of the frame.

## 2. What changes from today's Gilded Illumination

The characters stay exactly as they are. Only the world behind and around them becomes 3D, painted to the same rules.

| Part | Today | Hybrid |
|---|---|---|
| Characters | flat cutout figures | the same cutout figures, drawn per frame by the kit rig, stood in the set as camera-facing paper standees |
| Backgrounds and props | flat painted layers | real 3D models, but painted flat: one fill colour and one shade colour per surface, a hard cut between them, no smooth shading |
| Ink | ink stroke around every shape | ink lines drawn by the renderer on every silhouette, fold and object boundary in 3D; the characters keep their own ink |
| White lead | white strokes beside ink | a thin white-lead stroke beside the ink on lit faces |
| Paper grain | fixed to the frame | fixed to each 3D surface, so it does not swim when the camera moves |
| Gold | gold leaf that shines when light rakes it | the same, only on the story's one gold object: leaf squares, seams, red bole specks, a glint that sweeps once |
| Lamp light | painted glow | hard paper rings of warm light around the lamp, only in its room |
| Sun shadows | painted | real shadows, cut hard; characters cast and receive them as flat shapes |
| Camera | mostly locked or slow pans | one continuous move per scene: crane, push, arc, down to the gold object |
| Sky and far town | painted | still painted, on a flat card far behind the set |

The closing beat works the same way: the set dims to the gold object, which glows once (frames 158 to 179 of the test).

## 3. How it renders

1. Build the set in code from simple boxes, cylinders and spheres, each with a palette colour (`gl3d.Builder`).
2. Each frame, draw every character with the kit rig (`gcc.rig.figure`, with its acting, blinks and talking mouth) on its own transparent canvas, then stand it in the set facing the camera (`standee.Standee.card`).
3. Render with OpenGL (Python `moderngl`): a sun shadow pass, a paint pass (two-value fill and shade, grain, lamp rings, gold leaf), then an ink pass that finds edges from depth, normals and object ids, adds white lead, the gold glow and a light vignette.
4. Render at 2x and scale down for clean lines; encode with ffmpeg; then add the sound mix and burn the gold word captions (`hybrid/sound.py`, `hybrid/captions.py`).

It runs headless, on a CPU (about 0.85 s a frame here at full quality, 2.5 min for the 6 s test) or on a Modal GPU, which should be several times faster. No Blender, no browser.

## 4. What Teka Lang needs to adopt it

These wait for your yes:

1. Update the Gilded Illumination style file (`style/gilded-illumination.md`, which lives with Teka Lang, not in this project) with the table in section 2 as a "hybrid sets" option.
2. Copy `hybrid/` into the Teka Lang engine and point it at the same cutout rig Teka Lang already uses.
3. Run this test scene on Modal once to confirm it renders there.
4. Build a small library of reusable sets (sari-sari store, jeepney, kitchen, barangay hall) so each story reuses and recolours them.
5. Add to the blueprint's shot list: where the camera moves, which props sit in front of the characters, and where the gold object is.

## 5. Trade-offs

- **Standees turn with the camera.** A flat character always faces the camera, so orbits wider than about 30 degrees around a character look odd. Keep moves mostly in front of the characters, as Ricks Clips does.
- **Front view by default.** Characters face the camera, as in the stickman format, drawn by `hybrid/front.py`. The classic side view stays available (`view='side'`); a change between views needs a cut. There are no three-quarter views.
- **Standee shadows read as paper.** A character's shadow is the shape of the cutout (the round head shadow on the counter front in the test). That fits the paper look but is noticeable.
- **More work per story.** Each new location is a small 3D build in code. A set library keeps this down.
- **Brightness.** The test averages luma 117 (113 at its darkest before the closing dim, 77 during the dim). Colour saturation is moderate (average 27), so busy scenes may want stronger accent colours.
- **Captions.** The kit now defaults to gold word captions (one to three bold words at a time, the spoken word in gold), as used in The Candy Coin example. The vellum speech scroll is still available.
- **Voices.** The sari-sari test has talking mouths and no sound. The Candy Coin example adds a Kokoro TTS narrator (free, offline, English) with two quoted character lines; the speaking standee's mouth moves only on its own line. A project with its own narrator swaps in that voice and keeps the same files.
- **The style file was not available here**, so the test follows the Gilded Cosmos Cutout kit's style rules and palette. Check it against the Teka Lang style file before adopting.

## 6. Run it

```
pip install moderngl glcontext pycairo numpy pillow
# Linux without a display also needs EGL: libegl1 libegl-mesa0 libgl1-mesa-dri
GCC_KIT=/path/to/gilded-cosmos-starter-kit/kit/engine \
python3 tests/sari_sari/scene.py sheet out/sheet.png      # quick contact sheet
python3 tests/sari_sari/scene.py video out/test.mp4       # the clip (HYB_SS=1 for a fast draft)
```

## Defined sets (December 17, 2026)

The sets now carry painted textures, packed props, contact shading, depth haze and depth of field, with modelled light by default; the flat two-value cut in the table above is the `HYB_PAINT=strict` option. See `DEFINED_SETS.md`.

## Kit update, Dec 17 2026 (from the spear and shield comparison)
- **Glow:** `look['bloomK']` spreads light from bright warm pixels (candles, fire, lit windows, gold); `look['halos']` takes practical lights as `[(world xyz, radius m, (r,g,b), strength), ...]` and draws a soft halo around each. Both only add light. Code: `glow_pass` in `hybrid/gl3d.py`.
- **Looks:** `hybrid/looks.py` has presets `day, golden, sunset, dawn, night, candle, fire` (`look_for(name, wide, dist, interior)`, `sun_for(name)`). The night look is blue-violet moonlight that still passes the brightness floor; paint night skies violet, not navy.
- **Depth:** `inkMin` lets far ink thin out (0.35 for exteriors) and `inkFade` softens far ink toward the surface colour; `look_for` sets both with the haze.
- **Crowds:** `props.formation(...)` (block, wedge, column) plus `props.army(points, coat, helmet, weapon, ...)` build dense small soldiers with a cheap far version.
- **Ground:** new painted patterns `grass`, `dirt`, `cobble` (`Mat('8fb05a', pattern='grass')`).
- **Signs and counters:** use a clear digit font (DejaVu Serif Bold) for numbers; IM Fell's 0 and 1 read as O and I.
- **Framing:** in medium shots keep the standee at about a third to a half of the frame height so the set carries the shot; save fills of the frame for close-ups.

## Polish from the animated-shorts study, Dec 17 2026
Taken from the study's measured references (camera, character motion, faces). The Gilded Illumination look of the characters is unchanged: same ink, rim shade, white lead, grain and palette.
- **Camera (`hybrid/camera.py`).** `CamPath(frames).cut(...)`, `.glide(...)`, `.punch(f)`, `.kick(f)`, `.roll(f, deg)`, then `.at(f)` gives `eye, target, fov, roll`; `gl3d` reads `roll`. Holds creep in 0.15-0.35 %/frame, moves are 18-40 frame smootherstep glides, big reframes are hard cuts on the word, impacts kick about 3 px at 720p for 7 frames, emphasis rolls 3.6-8 degrees. `crossfade(f, cut)` (7 frames on a change of place) and `flash(f, cut)` (after the hook). `speed_report(at, frames)` measures px/frame the way the study did.
- **Faces (`hybrid/faces.py`).** `Look(face=Face(shape='square', eyes='lidded', brows='thick', nose='bulb', beard='full', mustache='walrus', ...))`. Head shapes: round (the classic), oval, long, square, pear, heart, bean, wide. Eyes: dot, lidded, narrow, round, beady, tired. Brows: thin, thick, bushy, arched, angry, unibrow. Noses: tick, button, bulb, long, broad, pointy. Hair: short, long, swept, bowl, curly, spiky, topknot, receding, balding, bald (or the Look's hair_style). Beards follow the jaw: full, short, long, forked, pointed, braid, stubble, goatee, chinstrap, mutton. Mustaches: thin, walrus, handlebar, chevron, pencil, droopy. Also ears, age lines, scar, mole, freckles, eye patch, round or square glasses, tilt and asymmetry. A Look with no Face draws the classic head, so older stories look the same.
- **Motion (`engine/gcc/acting.py`, `emoji.py`).** Blinks are 4 frames (half, shut, shut, half) every 0.5-2.3 s, plus a blink across every face change (`swap_blink`). Emoji faces land 2 frames before the word (`emoji_tracks(lead=2)`). `walk()` steps every 11 frames, bobs 4 % of the figure, lowest at contact, and leans 1-7 degrees with speed. `strike(f, hit)` gives the wind-up, the ~6-frame hold, the 1-frame strike and the 4-5 frame burst. `loll(f, at)` is the 12-degree head beat. `perform(..., still=True)` keeps extras still except on cue (they still blink). The old soft blink is `blinks(f, seed, every=(2.4, 5.0), dur=5, shape=None)`.
- **Skies (`hybrid/sky.py`).** `sky_backdrop(ctx, w, h, kind)` paints one smooth, dithered gradient (no colour bands), then a moon with a halo and stars at night, a sun and clouds by day, a low warm sun at dawn or sunset. Keep the sun or moon low (`low=0.6`) so the camera sees it above the land.
- **Sound.** No background music by default (`master(..., music_on=True)` brings the old bed back).

## Round 2 polish, Dec 17 2026 (faces, sun and moon, metal shine)

- Sky: the sun and moon are no longer inked discs. `sky_backdrop` paints them into the gradient as light: a soft core that melts into a wide glow (moon core #e6eef7 with a #bdd4f7 glow, warm low sun at dawn and sunset). Clouds are moved so they never cover the body. `moon()` and `sun()` stay for props.
- Metal shine: on day and dawn shots, metal props catch the light. In 3D sets, materials with `pattern='metal'` get one broad soft band, a small hot spot and a diagonal streak, scaled by the look's `shineK` (0 by default, so other stories are unchanged). Set it per shot from the time of day (spear and shield uses day 1.0, dawn 0.8, sunset 0.75, night 0.3). For 2D props, draw a sheen band and a small four-point sparkle; keep it off faces.
- Blocking: a prop in front of a character never crosses the face. Put barrels and racks behind the outer shoulder, and hold shields low or at the side in medium and close shots.
- Sound: `hybrid/sound.py` now has synthesised `clink`, `anvil_hit`, `crickets`, `breeze`, `flag_flutter` and `ambience_for(total, spans)` beds (street, field, night, indoor) with 0.4 s crossfades. Pass the bed to `master(..., amb=...)`. Still no music.
- Frame check: `python3 tools/short_qa.py final.mp4 qa_out [shots.json]` checks specs, loudness, silences, black, white, frozen and popping frames, and writes 2 s contact sheets to look over before delivery.
- Round 3 (same day): the sun and moon glow wider, with a smooth circular gradient that lifts the sky colour around them, and
  the disc stays the brightest part. `look_for` now sets `skyHaze=0.35`, so the sky card takes a third of the distance haze and
  the glow is not washed out (`gl3d` default 1.0 keeps the old behaviour). The moon's glow also fades out nearby stars.
