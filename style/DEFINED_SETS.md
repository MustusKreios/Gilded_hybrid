# Defined sets

Characters are unchanged. Only the 3D sets and how they are lit and finished changed.

Comparison sheets: `docs/candy_coin_before_after.jpg` and `docs/sari_sari_before_after.jpg` (old kit, modelled light, strict light).

## Why the old sets read flat (compared with the reference repo)
1. Walls and counters were single flat fills with no painted texture.
2. Hard two-value light with no contact shading, so nothing sat on anything.
3. Thin uniform ink lines and no depth cues (no haze, no depth blur).
4. Sparse set dressing: a few boxes on empty shelves.

## What changed
- Renderer (`gl3d.py`, same API): procedural painted patterns per material (planks, boards, blocks, tiles, corrugated metal, plaster, labels, cloth), contact shading (ambient occlusion) on sets only, soft contact shadows under each standee's feet, small tone jitter between objects, grime at wall bases, ink lines scaled by depth, depth haze, set-only colour grade, depth of field on close and medium shots (`auto_dof`), soft vignette.
- New prop library (`props.py`): shelf units filled with goods, jars, cans, bottles, sachet strips, hanging bags, crates, sacks, stools, plants, wall clock and fan, cables, power pole, corrugated roofs.
- Sari-sari set rebuilt with those props, packed back shelves, verdigris board wall, plank counter, tiled sidewalk, neighbour houses.
- Standee cards now record their feet so the contact shadow lands under them.

## Gilded rule relaxed
The strict Gilded rule is two flat values per surface with a hard lamp ring. The default is `paint='modelled'`: a soft terminator, sky and ground fill and a soft lamp falloff. The strict look is still there: set `HYB_PAINT=strict` or `set_look('strict')`. The sheets show both.

## Brightness
Mean frame luma (0-255), same frames:
- Candy Coin: old 125, modelled 119, strict 119 (every day frame 106 or more).
- Sari-sari: old 116, modelled 120, strict 120.
Shadows keep detail (5th percentile 21 to 28).

## Render time
About 1.9x per frame on CPU (Mesa llvmpipe): the 6 s sari-sari clip took 137 s before and 263 s after (0.76 s to 1.46 s per 1080x1920 frame). A GPU on Modal should cut this a lot.

## Platforms
Headless works as before. `HYB_GL_BACKEND=egl` or `default` picks the context; Linux tries EGL first, Windows and macOS try the default context first, so the Windows graphics fix stays compatible. On a bare Linux box: `apt-get install libegl1 libegl-mesa0 libgl1-mesa-dri`.
