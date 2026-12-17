# Skill: visual effects (optional module)

Use when a shot needs magic, power, an impact, atmosphere or a comic accent. Stories with no magic simply
never import it. Code: `engine/gcc/fx.py`. All effects are flat cut shapes with ink edges, never neon glow.

## Spells: the 7-step lifecycle

```python
spell = fx.Spell('fire', frm=hand, to=target, t0=500, scale=1.0, intensity=0.8)
spell.draw(ctx, f)                 # same camera layer as caster and target
dx, dy = spell.shake(f)            # add to the camera for the reaction
anticip = ...                      # drive the caster's wind-up from spell.t0 .. spell.f_cast
hit = spell.hit_flash(f)           # drive the target's hit_react
cues = audio.cues_from_spell(spell, charge_wav, cast_wav, impact_wav)
```

1 charge (motes gather, a ring grows, 0.2 to 0.4 s) then 2 core (three layers, pulsing) then 3 trail (tapered
ribbon on a curve, shedding chips, 0.15 to 0.45 s) then 4 burst (a flash of at most 2 frames, a flattened
shockwave, stretched chips) then 5 reaction (hit-stop 0.03 to 0.05 s, decaying shake 0.15 to 0.3 s, the target
flinches) then 6 sound (charge, cast, impact cues, pitch varied about 8%) then 7 aftermath (element motes for
1.5 to 3 s, then gone).

Presets: light, time, stone, fire, ice, lightning, void, water, air, nature. Pass `primary`, `secondary` or
`core` colours to make your own, and keep one colour per power for the whole series.

## Other effects
`aura()` flame-petal aura, `embers()`, `dust_motes()` (light shafts, quiet rooms), `rune_ring()` (abstract
carved marks, not real letters), `impact_star()` (comic hits, falls, slammed doors), `shake()`.

## Acting with effects
Charge: the caster winds up (`anticip`) and looks at the target. Cast: the arm leads, cloth lags.
Impact: the target flinches (`hit_react`), the camera shakes. Aftermath: everyone keeps breathing.
If the effect reads but the caster is a mannequin, the shot fails.

## Do not
White-outs, full-frame neon, flashes longer than 2 frames or brighter than 0.8, random particles that change
when you re-render a frame, effects that replace the acting.
