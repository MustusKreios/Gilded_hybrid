# Skill: sound effects and the mix

Use after the voice is final and the shot list is locked. Code: `hybrid/sound.py` (the default path),
`engine/gcc/audio.py` (the older kit of sound files).

## The default path: hybrid/sound.py
Each story has its own `stories/<name>/sound.py` (copy the one in `stories/gold_coin_sample/`). It lists cues
by frame and hands them to `master`:
```python
import hybrid.sound as S
def cues(total):
    sfx = S.bus(total)
    S.place(sfx, S.coin_drop(), FR(24), 0.9)            # on the frame the coin lands
    S.place(sfx, S.whoosh(), FR(147) - 0.22, 0.5)        # 0.2 s before a cut
    return sfx
S.master('stories/<name>/voice.wav', total, cues(total), out_path=sys.argv[1])   # no music bed by default
```
Sounds made from numbers, free: `coin_drop`, `tick`, `shimmer`, `whoosh`, `take_sting`, `pluck`, `boom`,
`crinkle`, `chirp_bird`; beds `ambience(total)` and `music(total, end_t, bpm=96)`.
`master` puts the voice on top with ambience and effects under it (no background music: pass `music_on=True` only
when a story asks for a bed, and it then ducks under the voice and fades on the closing beat), limits the peaks and normalises the
whole mix to -14 LUFS with a true-peak limiter at -2 dB. AAC can push a sharp transient up by a dB or more, so
`hybrid.captions --audio` encodes at 256k, measures the mp4 and trims the sound only if its true peak is over -1 dB.
Levels it aims for: ambience well under the voice (and a music bed, when one is asked for, about 8 dB under it). Tune with `music_gain`,
`amb_gain` and `sfx_gain`. A project's own sound library or music files can replace the beds.

## Targets
| Metric | Target |
|--------|--------|
| Integrated loudness | -14 LUFS (checked and trimmed by `audio.mix`) |
| True peak | at most -1 dBTP |
| Voice | high-pass 80 Hz + light compression (on by default, `polish_vo=True`) |
| Music bed | off by default; when a story asks for one, about -20 dB, ducked under the voice (sidechain) |
| Effects | about -16 to -8 dB, under the voice, never over a consonant |

## Effects on the cuts (lesson learned: sound must land where the picture cuts)
`audio.cue_map(SEQ.cut_starts_s(), duration, files)`: whoosh 0.2 s before each cut (not the first), impact
on the cut, tick 0.3 s after, a chime on the last cut. Then add story cues by hand:
`audio.Cue(path, at_seconds, gain_db)`.

## Sounds by niche (all in `audio.synth_kit(folder)`, free, made from numbers)
| Niche | Sounds |
|-------|--------|
| Story, fantasy, history | drone_bed, chime, bell, drum, whoosh, boom, hum, rustle, page_turn |
| Comedy | pop (a take), boing, rimshot (after a punchline), sad_trombone (a failure), tick_tock (awkward silence) |
| Drama, sympathy | heartbeat, swell, soft bell; and silence |
Swap in recorded or generated sounds when you have them; the mix does not care where a file came from.
If you generate sounds with a paid service, those use your credits, so plan the list first.

## Commands
```python
audio.mix('out/mix.wav', narration='vo.wav', music=kit['drone_bed'], cues=cues, duration=seconds)
audio.mux('out/silent.mp4', 'out/mix.wav', 'out/final.mp4')
audio.loudness('out/mix.wav')
```

## QC
Voice clear over everything; effects not clipping; mix at least as long as the picture; every cut has its accent;
comedy beats have their silence before the punchline.
