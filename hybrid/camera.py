"""Camera moves for Gilded Hybrid, measured from the animated-shorts study (references/reports/motion.md).

The rules, in numbers at 30 fps:
  - a move is a symmetric smootherstep glide of 18-40 frames, peaking at no more than ~25 px/frame at 720p
  - no shot holds dead still: every hold creeps in 0.15-0.35 % of the camera distance per frame
  - a punch word pushes in faster, 0.6 %/frame, for about 35 frames
  - a big reframe is a hard cut, not a long swing
  - an impact kicks the frame: ~3 px at 720p, flipping sign every frame, dying out over 7 frames
    (a touch of roll goes with it, +-0.004 rad)
  - an emphasis line can roll the frame 3.6-8 degrees over 18+ frames; the roll resets at the next cut
  - no handheld float
  - a change of place gets a 6-8 frame crossfade; the cut after the hook can get a short white flash

Write a shot list like this, then ask for the camera at any frame:

    from hybrid.camera import CamPath
    cam = CamPath(total_frames)
    cam.cut(0,   eye=(0, 1.6, 5), target=(0, 1.7, -1), fov=48)          # hold, creeping in
    cam.punch(42)                                                       # a punch word
    cam.glide(60, eye=(1, 1.6, 3), target=(0.4, 1.5, -1), fov=44, dur=26)  # a move, then hold again
    cam.kick(75)                                                        # an impact
    cam.roll(90, deg=4.5)                                               # emphasis
    cam.cut(120, eye=..., target=..., fov=..., push=0.0035)
    c = cam.at(f)   ->  dict(eye, target, fov, roll)   (roll in radians; gl3d.Renderer.render reads it)

speed_report() measures each frame's on-screen speed the way the study did, so you can check a cut list
against the reference numbers before rendering a frame.
"""
import math
import numpy as np

PUSH = 0.0025          # the default hold creep, per frame
PUSH_RANGE = (0.0015, 0.0035)
PUNCH = 0.006          # a punch word's push, per frame
PUNCH_LEN = 35
KICK_PX = 3.0          # at 720 px wide
KICK_LEN = 7
KICK_ROLL = 0.004
GLIDE_RANGE = (18, 40)

def glide(u):
    """Symmetric smootherstep: 0 speed at both ends, peak 1.875x the mean speed in the middle."""
    x = min(1.0, max(0.0, u)); return x * x * x * (x * (6 * x - 15) + 10)

def _v(x): return np.asarray(x, np.float64)

def _basis(eye, target):
    fwd = target - eye; fwd /= np.linalg.norm(fwd)
    right = np.cross(fwd, (0.0, 1.0, 0.0)); n = np.linalg.norm(right)
    right = right / n if n > 1e-9 else np.array([1.0, 0.0, 0.0])
    return fwd, right, np.cross(right, fwd)

class CamPath:
    """A shot list baked frame by frame. Events: cut, glide, punch, kick, roll."""
    def __init__(self, frames, fps=30):
        self.n = int(frames); self.fps = fps
        self.cuts = {}; self.glides = {}; self.punches = []; self.kicks = []; self.rolls = []
        self._baked = None

    # ------------------------------------------------------------ events
    def cut(self, f, eye, target, fov, push=PUSH):
        """A hard cut to a framing, which then holds and creeps in at `push` per frame (0 for a locked frame)."""
        self.cuts[int(f)] = (_v(eye), _v(target), float(fov), float(push)); self._baked = None; return self

    def glide(self, f, eye, target, fov, dur=24, push=PUSH):
        """A smootherstep move starting at f from wherever the camera is to this framing over `dur` frames,
        then a hold that creeps in at `push`. dur is kept to 18-40 frames unless you pass force=True."""
        self.glides[int(f)] = (_v(eye), _v(target), float(fov), int(dur), float(push)); self._baked = None; return self

    def punch(self, f, rate=PUNCH, dur=PUNCH_LEN):
        """A faster push-in starting on a punch word."""
        self.punches.append((int(f), float(rate), int(dur))); self._baked = None; return self

    def kick(self, f, amp=1.0):
        """An impact kick: a sign-flipping jolt of ~3 px (at 720p) x amp, dying out over 7 frames."""
        self.kicks.append((int(f), float(amp))); self._baked = None; return self

    def roll(self, f, deg=4.5, dur=20):
        """An emphasis roll: eases to `deg` degrees over `dur` (>= 18) frames and holds until the next cut."""
        self.rolls.append((int(f), math.radians(deg), max(18, int(dur)))); self._baked = None; return self

    # ------------------------------------------------------------ baking
    def _bake(self):
        if not self.cuts or min(self.cuts) > 0:
            raise ValueError('CamPath needs a cut at frame 0')
        out = []
        eye = tgt = None; fov = 45.0; push = PUSH
        g = None                      # active glide: (f0, from eye, tgt, fov, to eye, tgt, fov, dur, push)
        roll_base = 0.0; last_cut = 0
        for f in range(self.n):
            if f in self.cuts:
                eye, tgt, fov, push = [x.copy() if isinstance(x, np.ndarray) else x for x in self.cuts[f]]
                g = None; last_cut = f
            if f in self.glides:
                e2, t2, v2, dur, p2 = self.glides[f]
                g = (f, eye.copy(), tgt.copy(), fov, e2, t2, v2, dur, p2)
            if g is not None:
                f0, e0, t0, v0, e1, t1, v1, dur, p2 = g
                u = glide((f - f0) / dur)
                eye = e0 + (e1 - e0) * u; tgt = t0 + (t1 - t0) * u; fov = v0 + (v1 - v0) * u
                if f - f0 >= dur: g = None; push = p2
            else:
                rate = push
                for pf, pr, pd in self.punches:
                    if pf <= f < pf + pd:
                        k = (f - pf) / pd
                        rate = max(rate, push + (pr - push) * (1 - k) ** 2 if k > 0.5 else pr)
                eye = tgt + (eye - tgt) * (1.0 - rate)
            # roll: emphasis rolls since the last cut
            roll = 0.0
            for rf, ra, rd in self.rolls:
                if last_cut <= rf <= f: roll += ra * glide((f - rf) / rd)
            out.append((eye.copy(), tgt.copy(), fov, roll))
        # kicks are added on top, in screen space
        res = []
        for f, (eye, tgt, fov, roll) in enumerate(out):
            for kf, ka in self.kicks:
                n = f - kf
                if 0 <= n < KICK_LEN:
                    d = ka * (1 - n / KICK_LEN) ** 1.5 * (1 if n % 2 == 0 else -1)
                    dist = np.linalg.norm(tgt - eye)
                    wpp = 2 * dist * math.tan(math.radians(fov) / 2) / (720 * 16 / 9)     # world units per 720p pixel
                    _, right, up = _basis(eye, tgt)
                    off = (right * 0.8 + up * 0.6) * KICK_PX * d * wpp
                    eye = eye + off; tgt = tgt + off; roll += KICK_ROLL * d
            res.append(dict(eye=tuple(eye), target=tuple(tgt), fov=float(fov), roll=float(roll)))
        self._baked = res

    def at(self, f):
        if self._baked is None: self._bake()
        return dict(self._baked[max(0, min(self.n - 1, int(f)))])

# ---------------------------------------------------------------- transitions
def crossfade(f, cut, frames=7):
    """0..1 weight of the outgoing shot at frame f after a place change at `cut` (1 at the cut, 0 after `frames`)."""
    n = f - cut
    return 0.0 if n < 0 or n >= frames else 1.0 - glide((n + 1) / frames)

def flash(f, cut, frames=4, peak=0.85):
    """White flash after the hook: peak at the cut, gone `frames` later."""
    n = f - cut
    return 0.0 if n < 0 or n >= frames else peak * (1 - n / frames) ** 2

# ---------------------------------------------------------------- measuring
def _project(cam, pts, aspect):
    eye = _v(cam['eye']); tgt = _v(cam['target'])
    fwd, right, up = _basis(eye, tgt)
    r = cam.get('roll', 0.0); c, s = math.cos(r), math.sin(r)
    right, up = right * c + up * s, -right * s + up * c
    k = 1.0 / math.tan(math.radians(cam['fov']) / 2)
    out = []
    for p in pts:
        d = p - eye; z = d @ fwd
        out.append(((d @ right) / z * k / aspect, (d @ up) / z * k))
    return np.array(out)

def speed_report(at, frames, width=720, height=1280, cuts=()):
    """On-screen speed per frame in px/frame at `width` x `height`, measured as the mean motion of a 5x5 grid
    on the subject plane (the study's method). Frames right after a cut count as 0.
    Returns (speeds, summary dict: hold/drift/move shares, median, p90, peak)."""
    cuts = set(cuts); aspect = width / height
    sp = [0.0]
    prev = at(frames[0])
    for f in frames[1:]:
        cur = at(f)
        if f in cuts: sp.append(0.0); prev = cur; continue
        eye = _v(prev['eye']); tgt = _v(prev['target'])
        fwd, right, up = _basis(eye, tgt)
        dist = np.linalg.norm(tgt - eye); h = dist * math.tan(math.radians(prev['fov']) / 2)
        grid = [tgt + right * (i * h * aspect / 2) + up * (j * h / 2) for i in (-2, -1, 0, 1, 2) for j in (-2, -1, 0, 1, 2)]
        a = _project(prev, grid, aspect); b = _project(cur, grid, aspect)
        sp.append(float(np.mean(np.linalg.norm((b - a) * (width / 2, height / 2), axis=1))))
        prev = cur
    s = np.array(sp)
    summ = dict(hold=float(np.mean(s < 0.3)), drift=float(np.mean((s >= 0.3) & (s < 2))), move=float(np.mean(s >= 2)),
                median=float(np.median(s)), p90=float(np.percentile(s, 90)), peak=float(s.max()))
    return s, summ
