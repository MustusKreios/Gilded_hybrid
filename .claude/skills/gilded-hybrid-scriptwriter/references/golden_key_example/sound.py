"""The Golden Key: sound cues from plan_frames.json (the script writer's shot plan), then the master mix.

    python stories/golden_key/sound.py out/golden_key_mix.wav

Loop ending: the music never fades (music_end after the last frame), so the cut back to frame 0 is seamless.
"""
import os, sys, json
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.abspath(os.path.join(HERE, '..', '..')))
from hybrid import sound as S

PLAN = json.load(open(os.path.join(HERE, 'plan_frames.json'), encoding='utf-8'))
CLIPS = dict(whoosh=S.whoosh, take_sting=S.take_sting, shimmer=S.shimmer, boom=S.boom, coin_drop=S.coin_drop,
             tick=S.tick, crinkle=S.crinkle, pluck=lambda: S.pluck(196.0, 1.4, 0.55))

def cues(total):
    sfx = S.bus(total); fps = PLAN['fps']
    for c in PLAN['cuts']:                                   # a soft whoosh 0.22 s before each cut
        S.place(sfx, S.whoosh(), c / fps - 0.22, 0.3, S.rng.uniform(-0.4, 0.4))
    for e in PLAN['events']:
        if e['do'] == 'glint': S.place(sfx, S.shimmer(0.9, 1568.0), e['t'], 0.4, 0.0)
        elif e['do'] == 'glow': S.place(sfx, S.shimmer(1.4, 1046.5), e['t'], 0.5, 0.0)
        elif e['do'] == 'sfx' and e.get('name') in CLIPS: S.place(sfx, CLIPS[e['name']](), e['t'], 0.6, 0.0)
    return sfx

if __name__ == '__main__':
    total = PLAN['total']
    music_end = total + 1 if PLAN.get('ending') == 'loop' else total - 0.8
    S.master(os.path.join(HERE, 'voice.wav'), total, cues(total), music_end=music_end, out_path=sys.argv[1])
