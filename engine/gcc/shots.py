"""Gilded Cosmos Cutout: shot list -> film (story-agnostic storyboard sync).

The house rule: every narration line gets a shot, no frame is rendered that the script did not ask
for, and cuts land on the line that turns. Write the shot list once, then:

    seq = Sequence([
        Shot('wide',  0,   90, draw=shot_wide,  dial='cutout', framing='wide',   note='kitchen, Lola enters'),
        Shot('react', 90,  150, draw=shot_close, dial='cutout', framing='close', note='Kuya double take'),
    ], lines=LINES)
    seq.check()            # gaps, overlaps, lines with no shot, too long on one dial
    film.run(seq.draw, seq.n_frames)

Each shot's draw(ctx, f, lf) gets the film frame f and the shot-local frame lf.
Sequence.from_json() reads the same list from a file, to_markdown() prints it for review.
Shot lengths by format (house guidance, not enforced):
  short-form 9:16  hook shot <= 2 s, most shots 1.5-3 s, a change every 2-3 s, loop the last frame to the first
  long-form 16:9   2-6 s per shot, hold longer on emotional beats, a pattern break every 20-40 s
"""
import json
from dataclasses import dataclass, field
from . import core

@dataclass
class Shot:
    name: str
    start: int                 # first frame (inclusive)
    end: int                   # last frame (exclusive)
    draw: object = None        # draw(ctx, f, lf)
    dial: str = 'cutout'       # 'gilded' | 'cutout' | 'cosmos'
    framing: str = 'medium'    # 'wide' | 'medium' | 'close' | 'ecu' | 'insert'
    note: str = ''
    line: int = None           # index of the narration line this shot covers (optional)
    @property
    def length(self): return self.end - self.start

class Sequence:
    def __init__(self, shots, lines=None, fps=None, end_card=None):
        self.shots = sorted(shots, key=lambda s: s.start); self.lines = lines or []
        self.fps = fps or core.FPS; self.end_card = end_card
    @property
    def n_frames(self): return max(s.end for s in self.shots)

    def shot_at(self, f):
        for s in self.shots:
            if s.start <= f < s.end: return s
        return None

    def draw(self, ctx, f):
        s = self.shot_at(f)
        if s is None or s.draw is None:
            ctx.set_source_rgb(*core.NIGHT2); ctx.paint(); return
        s.draw(ctx, f, f - s.start)

    def check(self, max_dial_s=30, min_shot_s=0.5, verbose=True):
        """Returns a list of problems (strings). Prints them unless verbose=False."""
        p, fps = [], self.fps
        for a, b in zip(self.shots, self.shots[1:]):
            if b.start > a.end: p.append(f'gap: frames {a.end}-{b.start} after "{a.name}" have no shot')
            if b.start < a.end: p.append(f'overlap: "{a.name}" and "{b.name}" share frames {b.start}-{a.end}')
        for s in self.shots:
            if s.length < min_shot_s * fps: p.append(f'short: "{s.name}" is {s.length / fps:.2f} s')
            if s.draw is None: p.append(f'empty: "{s.name}" has no draw function')
        run, dial, t0 = 0, None, 0
        for s in self.shots:
            if s.dial != dial: dial, t0 = s.dial, s.start
            if (s.end - t0) / fps > max_dial_s: p.append(f'dial: {dial} held {(s.end - t0) / fps:.0f} s up to "{s.name}" (change the dial or the framing)'); t0 = s.end
        for i, (a, b, text) in enumerate(self.lines):
            mid = (a + b) // 2
            if self.shot_at(mid) is None: p.append(f'line {i} "{text[:40]}" has no shot')
        if self.lines and self.n_frames < self.lines[-1][1]:
            p.append(f'picture ends at {self.n_frames} but the last line ends at {self.lines[-1][1]}')
        if verbose:
            print('shot list OK' if not p else '\n'.join('  - ' + x for x in p))
        return p

    def cut_starts_s(self):
        """Cut times in seconds, for audio.cue_map (sound accents on picture cuts)."""
        return [s.start / self.fps for s in self.shots]

    def to_markdown(self):
        rows = ['| # | Shot | Frames | Seconds | Dial | Framing | Line | Note |', '|---|---|---|---|---|---|---|---|']
        for i, s in enumerate(self.shots, 1):
            line = ''
            for a, b, t in self.lines:
                if a < s.end and b > s.start: line = (line + ' / ' if line else '') + t
            rows.append(f'| {i} | {s.name} | {s.start}-{s.end} | {s.start / self.fps:.1f}-{s.end / self.fps:.1f} | {s.dial} | {s.framing} | {line} | {s.note} |')
        return '\n'.join(rows)

    @classmethod
    def from_json(cls, path, draws, lines=None, fps=None):
        """path: [{"name", "start", "end", "dial", "framing", "note"}] with start/end in frames,
        or "start_s"/"end_s" in seconds. draws: {name: function}."""
        fps = fps or core.FPS; data = json.load(open(path, encoding='utf-8'))
        shots = []
        for d in data:
            a = d['start'] if 'start' in d else int(round(d['start_s'] * fps))
            b = d['end'] if 'end' in d else int(round(d['end_s'] * fps))
            shots.append(Shot(d['name'], a, b, draws.get(d['name']), d.get('dial', 'cutout'), d.get('framing', 'medium'), d.get('note', '')))
        return cls(shots, lines, fps)
