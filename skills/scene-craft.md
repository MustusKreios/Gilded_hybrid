# Skill: scene craft (building a finished shot)

Use for every scene of every film. A scene is 2 to 4 shots on one set, cut where the script turns.
Reference: `stories/demo/scene.py`.

## The 8 failures that make a render look cheap (never repeat)

| # | Failure | Fix |
|---|---------|-----|
| 1 | A character is one ellipse head and dots | Use `figure()` with a `Look`; give each cast member their own colours, hair and garment |
| 2 | The ground is one grey fill | 3 to 5 depth layers through the camera (`apply(ctx, 0.35 / 0.7 / 1.0 / 1.45)`); grounds are ultramarine, teal or sage, never grey |
| 3 | Props and trees in one flat row | Stagger sizes and depths; one or two big foreground shapes frame the shot |
| 4 | Gold drawn as a yellow outline | `gold_leaf()` or `gold_opening()` with a light function from something in the picture |
| 5 | Captions as small ALL CAPS slogans | `draw_scroll()` at 44 px or more, sentence case, timed from the real voice |
| 6 | Every frame the same | Each shot has a camera move and at least one moving thing (a face, a limb, light, dust) |
| 7 | One "plate" per chapter (an icon and a title) | Each scene = 2 to 4 shots (wide, medium or close, extreme close) on the same set |
| 8 | Paper grain you cannot see | `film.render_frame` adds it; do not switch it off |

## Structure

```python
SET = dict(door=[...], a_x=760, floor_y=800)          # fixed stage positions (1920x1080 stage units)
LINES = captions.lines_from_words('alignment.json')   # (start_frame, end_frame, text)

def world(ctx, cam, f, poses):                         # the whole set, drawn through layers
    ctx.save(); cam.apply(ctx, 0.35); backdrop(ctx); ctx.restore()
    ctx.save(); cam.apply(ctx, 0.7);  far_things(ctx); ctx.restore()
    ctx.save(); cam.apply(ctx, 1.0);  ground(ctx); people(ctx, poses); ctx.restore()
    ctx.save(); cam.apply(ctx, 1.45); foreground(ctx); ctx.restore()

def shot_wide(ctx, f, lf): world(ctx, StageCam(cx=..., z=...), f, ...)
SEQ = shots.Sequence([Shot('wide', 0, 90, shot_wide), ...], lines=LINES)
```

Shots change the camera on the **same world**, so continuity is free. `StageCam` frames the stage for
9:16; check `core.is_vertical()` where a 9:16 shot needs a wider zoom or a different centre.

## People
- In a wide, the main character is at least a third of the frame height. Every scene gets one close-up.
- Acting follows `skills/character-acting.md`.
- Draw order: back props, far limbs, back cloth, legs, body, head and face, front cloth, near arm and hand (the rig does this).

## QC gate (before any full render)
1. `python3 stories/<name>/scene.py check` (shot list against the lines).
2. `python3 stories/<name>/scene.py sheet out/sheet.png <one frame per shot>` and look at it against the 8 failures.
3. For 9:16 also: `GCC_CANVAS=1080x1920 python3 ... sheet out/sheet_9x16.png ...`; faces must stay out of the scroll band.
4. Fix, repeat. Only then `video`.
