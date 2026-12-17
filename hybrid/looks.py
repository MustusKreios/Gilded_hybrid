"""Time-of-day and room looks for Gilded Hybrid sets: one dict per look, merged into the renderer's look.

    from hybrid.looks import look_for, sun_for
    look.update(look_for('night', wide=True))
    light = dict(dir=sun_for('night'), center=..., box=...)

Each look sets the sky and ground fill (hemiSky, hemiGround), the set exposure, saturation and contrast,
the haze colour and depth, how far ink softens, and the bloom that makes practical lights glow.
They are tuned to pass the Shorts brightness check: mean luma 105 or more by day, 90 or more at night
(the night look sits near 105 so a single floor of 105 still passes).

Looks: day, golden (late afternoon), sunset, night (blue-violet moonlight, warm windows glow),
candle (a dark room lit by a candle), fire (a forge or hearth), dawn.
"""
from .gl3d import hexc

LOOKS = dict(
    day=dict(hemiSky=(1.06, 1.05, 1.06), hemiGround=(0.88, 0.86, 0.92), setExpo=1.30, setSat=1.04, setContrast=1.02,
             haze='b9cbe0', bloomK=0.35, bloomT=0.80),
    golden=dict(hemiSky=(1.12, 1.0, 0.86), hemiGround=(0.92, 0.82, 0.76), setExpo=1.30, setSat=1.08, setContrast=1.04,
                haze='f0c8a0', bloomK=0.45, bloomT=0.76),
    sunset=dict(hemiSky=(1.16, 0.90, 0.80), hemiGround=(0.86, 0.70, 0.74), setExpo=1.30, setSat=1.10, setContrast=1.04,
                haze='e8a27a', bloomK=0.55, bloomT=0.72),
    dawn=dict(hemiSky=(1.12, 1.0, 0.90), hemiGround=(0.90, 0.80, 0.80), setExpo=1.30, setSat=1.06, setContrast=1.03,
              haze='f0c09a', bloomK=0.45, bloomT=0.74),
    night=dict(hemiSky=(0.80, 0.80, 1.18), hemiGround=(0.62, 0.56, 0.92), setExpo=1.34, setSat=1.12, setContrast=1.0,
               haze='5a4f9c', bloomK=0.85, bloomT=0.62),
    candle=dict(hemiSky=(0.92, 0.78, 0.86), hemiGround=(0.70, 0.56, 0.68), setExpo=1.36, setSat=1.10, setContrast=1.0,
                haze='4a2a48', bloomK=0.9, bloomT=0.62),
    fire=dict(hemiSky=(0.98, 0.84, 0.80), hemiGround=(0.74, 0.60, 0.64), setExpo=1.34, setSat=1.08, setContrast=1.02,
              haze='4a2a3a', bloomK=0.9, bloomT=0.62),
)
SUN = dict(day=(0.55, 0.78, 0.58), golden=(0.8, 0.45, 0.45), sunset=(0.85, 0.34, 0.40), dawn=(-0.75, 0.45, 0.55),
           night=(-0.45, 0.8, 0.45), candle=(0.3, 0.9, 0.3), fire=(0.2, 0.9, 0.5))

def look_for(name, wide=False, dist=3.0, interior=False):
    """The look keys for a time of day or room. wide: an establishing or aerial shot (long haze, thin far ink).
    dist: camera to subject in metres, so the haze starts just behind the subject."""
    L = dict(LOOKS[name]); haze = hexc(L.pop('haze'))
    L['skyHaze'] = 0.35                 # the sky takes a third of the haze, so the sun and moon glow stays clear
    if wide:
        L.update(hazeCol=haze, hazeK=0.50, hazeStart=12.0, hazeLen=110.0, inkMin=0.35, inkFade=0.75, inkFadeStart=20.0,
                 inkFadeLen=60.0, lineW=1.9)
    elif interior:
        L.update(hazeCol=haze, hazeK=0.30, hazeStart=max(2.0, dist), hazeLen=7.0, inkMin=0.45, inkFade=0.5,
                 inkFadeStart=dist + 1.5, inkFadeLen=6.0)
    else:
        L.update(hazeCol=haze, hazeK=0.45, hazeStart=max(4.0, dist + 1.5), hazeLen=45.0, inkMin=0.35, inkFade=0.7,
                 inkFadeStart=dist + 3.0, inkFadeLen=25.0)
    return L

def sun_for(name):
    return SUN[name]
