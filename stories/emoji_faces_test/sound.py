"""Emoji faces test: sound effects on the face beats, then the master mix (hybrid.sound).

    python stories/emoji_faces_test/sound.py out/emoji_mix.wav

The cues read the same emoji beats as the scene, so a face moved in lines.json moves its sound too.
"""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, '..', '..'))
sys.path.insert(0, ROOT); sys.path.insert(0, os.path.join(ROOT, 'engine'))
import json
from hybrid import sound as S
from gcc.emoji import face_beats

V = json.load(open(os.path.join(HERE, 'voice.json')))
B = {face: t for t, who, face in face_beats(os.path.join(HERE, 'lines.json'), os.path.join(HERE, 'words.json'))}

def cues(total):
    sfx = S.bus(total)
    t = 0.0
    while t < B['dizzy'] - 0.2:                                        # the coin rattles as it spins
        S.place(sfx, S.tick(), t, 0.18, 0.15); t += 0.16
    for k in ('thinking', 'annoyed', 'dizzy', 'laughing', 'angry'):     # soft whooshes into cuts
        S.place(sfx, S.whoosh(), B[k] - 0.3, 0.3, S.rng.uniform(-0.4, 0.4))
    for k, hz in (('surprised', 1318.5), ('dread', 1568.0)):          # "And round", "And round"
        S.place(sfx, S.shimmer(0.7, hz), B[k], 0.35, 0.0)
    S.place(sfx, S.coin_drop() * 0.7, B['dizzy'] + 0.35, 0.7, 0.15)    # the coin falls flat
    S.place(sfx, S.take_sting(), B['dizzy'], 0.5, 0.0)                 # spiral eyes
    S.place(sfx, S.pluck(196.0, 1.4, 0.55), B['angry'], 0.5, 0.0)      # "Nena did not."
    S.place(sfx, S.pluck(146.8, 1.6, 0.55), B['angry'] + 0.18, 0.45, 0.0)
    return sfx

if __name__ == '__main__':
    total = V['total']
    S.master(os.path.join(HERE, 'voice.wav'), total, cues(total), music_end=total - 0.6, out_path=sys.argv[1])
