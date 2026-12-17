"""2D characters as paper standees in a 3D set.

A character is drawn each frame by the Gilded Cosmos Cutout rig (gcc.rig.figure, with its acting,
talking mouth, blinks and walk) onto its own transparent canvas, then stood in the 3D set as a
camera-facing card whose feet sit on a world point. The 2D drawing keeps its own ink, rim shade,
white lead and paper grain; the set adds only its shadow (one flat cut) and lamp rings.
"""
import os, sys, math
import numpy as np
import cairo

KIT = os.environ.get('GCC_KIT', os.path.join(os.path.dirname(__file__), '..', 'engine'))
sys.path.insert(0, os.path.abspath(KIT))
from gcc import core as gcc_core           # noqa: E402
from gcc.rig import figure                 # noqa: E402

from .gl3d import Card, billboard_axes
from .front import figure_front     # noqa: E402  front view (the default for standees)

RIG_UNIT = 333.0      # rig pixels from feet to the top of the head at s=1 (measured)

def surface_to_rgba(surf):
    """Cairo ARGB32 (premultiplied BGRA) -> straight-alpha RGBA uint8."""
    surf.flush()
    w, h = surf.get_width(), surf.get_height()
    a = np.frombuffer(surf.get_data(), np.uint8).reshape(h, surf.get_stride() // 4, 4)[:, :w].astype(np.float32)
    al = a[..., 3:4]
    rgb = np.where(al > 0, a[..., [2, 1, 0]] * 255.0 / np.maximum(al, 1), 0)
    return np.concatenate([np.clip(rgb, 0, 255), al], axis=2).astype(np.uint8)

class Standee:
    """One cast member as a standee.
    look      gcc.rig.Look; height_m: feet to head top in metres; s: drawing scale (texture sharpness).
    view      'front' (default) faces the camera with both eyes, like 2.5D stickman Shorts;
              'side' is the classic Gilded profile. face=+1/-1 picks the gesturing arm and the eye glance
              in front view, and the facing direction in side view."""
    def __init__(self, look, height_m, s=4.0, canvas=(1150, 1500), feet_px=None, shade_tint=(0.80, 0.76, 0.86), view='front'):
        self.look = look; self.height_m = height_m; self.s = s
        self.view = view      # 'front': faces the camera (default); 'side': the classic Gilded profile
        self.cw, self.ch = canvas
        self.fx, self.fy = feet_px or (canvas[0] / 2, canvas[1] - 50)
        self.mpp = height_m / (RIG_UNIT * s)
        self.shade_tint = shade_tint
        self.last = None

    def draw(self, f, pose, face=1, dy_px=0.0):
        surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, self.cw, self.ch)
        ctx = cairo.Context(surf); ctx.set_line_join(cairo.LINE_JOIN_ROUND)
        draw_fn = figure_front if self.view == 'front' else figure
        pts = draw_fn(ctx, self.fx, self.fy + dy_px * self.s, self.s, face, pose, f, self.look)
        return surface_to_rgba(surf), pts

    def card(self, f, pose, feet_world, eye, face=1, dy_px=0.0):
        """Draw frame f and stand it at feet_world, turned to the camera at eye. Returns (Card, points),
        where points are the rig's named points (hand, head, ...) moved into world space."""
        rgba, pts = self.draw(f, pose, face, dy_px)
        right, up, n = billboard_axes(eye, feet_world)
        F = np.asarray(feet_world, np.float64)
        origin = F - right * self.fx * self.mpp - up * (self.ch - self.fy) * self.mpp
        size = (self.cw * self.mpp, self.ch * self.mpp)
        def to_world(p):
            return origin + right * p[0] * self.mpp + up * (self.ch - p[1]) * self.mpp
        world = {}
        for k, v in pts.items():
            try:
                if isinstance(v, (tuple, list)) and len(v) == 2 and all(isinstance(x, (int, float)) for x in v):
                    world[k] = to_world(v)
            except Exception:
                pass
        card = Card(rgba, origin, right, up, size, normal=tuple(n), shade_tint=self.shade_tint)
        card.feet = F                      # where the soles touch the ground (gl3d draws a contact shadow there)
        return card, world

def painted_card(w, h, paint):
    """A flat painted picture (sky, sign, poster) for the set: paint(ctx, w, h) draws it with cairo."""
    surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, w, h)
    ctx = cairo.Context(surf); ctx.set_line_join(cairo.LINE_JOIN_ROUND)
    paint(ctx, w, h)
    return surface_to_rgba(surf)
