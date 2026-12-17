"""The Candy Coin: where each sound effect lands, then the master mix (hybrid.sound).

    python stories/gold_coin_sample/sound.py out/candy_coin_mix.wav

Cues are placed on the scene's own beat frames, so they follow the story if the timing changes.
"""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.abspath(os.path.join(HERE, '..', '..')))
import json
from hybrid import sound as S

V = json.load(open(os.path.join(HERE, 'voice.json')))
FPS = 30
FR = lambda f: f / FPS                       # frame -> seconds

def cues(total):
    sfx = S.bus(total)
    S.place(sfx, S.coin_drop(), FR(24) - 0.01, 0.9, 0.2)              # the coin lands on the counter
    S.place(sfx, S.shimmer(), FR(26), 0.6, 0.1)                       # and glints
    S.place(sfx, S.take_sting(), FR(119), 0.6, -0.2)                  # Nena's take on "fainted"
    for c in (147, 245, 420, 480, 528, 700, 782):                     # soft whooshes into cuts
        S.place(sfx, S.whoosh(), FR(c) - 0.22, 0.35, S.rng.uniform(-0.4, 0.4))
    S.place(sfx, S.tick(), FR(262), 0.6, -0.1)                        # she picks it up
    for e, b in zip((294, 330, 370), (1318.5, 1568.0, 1760.0)):       # heavy / a king's face / older than her grandmother
        S.place(sfx, S.shimmer(0.9, b), FR(e + 2), 0.45, 0.0)
    S.place(sfx, S.pluck(196.0, 1.4, 0.55), FR(483), 0.55, 0.0)       # the twist: "His lola's junk drawer"
    S.place(sfx, S.pluck(146.8, 1.6, 0.55), FR(483) + 0.18, 0.5, 0.0)
    S.place(sfx, S.boom(), FR(703), 0.6, 0.0)                          # worth more than the whole store
    S.place(sfx, S.shimmer(1.4, 1046.5), FR(705), 0.5, 0.0)
    S.place(sfx, S.coin_drop() * 0.6, FR(719), 0.6, 0.1)              # she lays it down
    S.place(sfx, S.lp_fast(S.crinkle(), 6000, 2), FR(781), 0.55, 0.3) # candy wrapper
    S.place(sfx, S.shimmer(2.0, 2093.0), FR(852), 0.6, 0.0)           # the closing glow
    return sfx

if __name__ == '__main__':
    total = V['total']
    S.master(os.path.join(HERE, 'voice.wav'), total, cues(total), music_end=FR(848), out_path=sys.argv[1])
