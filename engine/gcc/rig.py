"""Gilded Cosmos Cutout: articulated cutout figure rig (story-agnostic).

figure() is the original render.py cutout rig with its geometry unchanged, plus:
  * a Look (costume colours, garment, hair, beard) so any cast member can be built,
  * a talking mouth (open amount, width and smile per frame; drive it from lipsync.py),
  * blinks, brows, pupil look direction (drive them from acting.py).

With Look(mouth=False) and no face keys in the pose, it draws exactly what the original rig drew.

Rig space: feet at (0, 0), figure faces +x, about 330 px tall at s=1. Angles are radians.
Pose keys (all optional):
  armN, armF   (shoulder angle, elbow bend) for the near / far arm. 1.45 = hanging down.
  lean         whole-body tilt.          head      head tilt.
  legs         stride (+/-).             crouch    0..1 knees bend.
  scarf        scarf flutter 0..1.       scarf_col override scarf colour this frame.
  eye_glow     0..1 glowing iris (power, revelation).  (old name eye_gold also accepted)
  mouth        0..1 open amount (None = closed mouth if the Look has one).
  mouth_w      mouth width factor (0.6 round 'O', 1 normal, 1.3 wide 'E').
  smile        -1 (down) .. 1 (up) mouth curve.
  blink        0 open .. 1 shut.         look      (dx, dy) pupil shift in px (max ~3).
  brow         brow lift in px (+ up).   brow_tilt + = inner end down (anger), - = worry.
  dizzy        0..1 spiral eyes that turn slowly (the 😵‍💫 face); they replace the pupils and still blink.
"""
import math
from dataclasses import dataclass, field, replace
from .core import *   # noqa: F401,F403  (palette, shape, capsule, limb, dark, ...)
from . import core as _c

MOUTH_DARK = hexc('4a1612'); TONGUE = hexc('b0555a'); TEETH = hexc('f1e6cf')

@dataclass
class Look:
    """Costume and features of one cast member. Defaults: the sage-tunic traveller."""
    skin: tuple = SKIN
    cheek: tuple = ROSE            # rose dot on the cheek (None to omit)
    hair: tuple = HAIR
    hair_shine: tuple = OCHRE
    hair_style: str = 'short'      # 'short' | 'long' | 'hood' | 'none'
    beard: bool = False
    tunic: tuple = SAGE
    tunic_shade: tuple = SAGE_D    # second cut shape on the back, far sleeve
    sleeve: tuple = None           # default: tunic
    sleeve_far: tuple = None       # default: tunic_shade
    garment: str = 'tunic'         # 'tunic' | 'robe' (ankle length)
    belt: tuple = OCHRE            # None to omit
    leg: tuple = PBLUE
    leg_far: tuple = PBLUE_D
    boot: tuple = HAIR
    boot_far: tuple = None         # default: dark(boot, 1.2)
    scarf: tuple = VERM            # None for no scarf
    eye_glow_col: tuple = GOLD_TOP
    mouth: bool = True             # draw a mouth (False reproduces the original look)
    face: object = None            # hybrid.faces.Face: own head shape, eyes, brows, nose, hair, beard cut (None: classic face)

    def but(self, **kw):
        """Copy with changes: Look().but(tunic=VERM, hair_style='long')."""
        return replace(self, **kw)

DEFAULT_LOOK = Look()

def _mouth(ctx, cx, cy, open_k, w_k, smile, look):
    """Profile-facing cutout mouth. open_k 0..1, w_k width factor, smile -1..1."""
    w = 9.0 * w_k; curve = 3.2 * smile
    if open_k <= 0.06:   # closed: a single ink curve, ends lifted by the smile
        ctx.new_path(); ctx.move_to(cx - w, cy - curve)
        ctx.curve_to(cx - w * 0.3, cy + curve * 0.6, cx + w * 0.3, cy + curve * 0.6, cx + w, cy - curve)
        ctx.set_source_rgb(*INK); ctx.set_line_width(2.0); ctx.set_line_cap(cairo.LINE_CAP_ROUND); ctx.stroke()
        ctx.set_line_cap(cairo.LINE_CAP_BUTT); return
    hgt = 2.5 + 13.0 * open_k
    def mk():
        ctx.new_path(); ctx.move_to(cx - w, cy - curve)
        ctx.curve_to(cx - w * 0.4, cy - hgt * 0.35 - curve * 0.2, cx + w * 0.4, cy - hgt * 0.35 - curve * 0.2, cx + w, cy - curve)
        ctx.curve_to(cx + w * 0.7, cy + hgt * 0.9, cx - w * 0.7, cy + hgt * 0.9, cx - w, cy - curve); ctx.close_path()
    mk(); ctx.set_source_rgb(*MOUTH_DARK); ctx.fill()
    ctx.save(); mk(); ctx.clip()
    if open_k > 0.35:   # upper teeth strip + tongue: flat cut shapes inside the opening
        ctx.rectangle(cx - w, cy - hgt * 0.4 - 2, 2 * w, 3.2 + 1.5 * open_k); ctx.set_source_rgb(*TEETH); ctx.fill()
        ellipse(ctx, cx, cy + hgt * 0.75, w * 0.75, hgt * 0.35); ctx.set_source_rgb(*TONGUE); ctx.fill()
    ctx.restore()
    mk(); ctx.set_source_rgb(*INK); ctx.set_line_width(2.0); ctx.set_line_join(cairo.LINE_JOIN_ROUND); ctx.stroke()

BLUSH = hexc('d9606e'); SWEAT = hexc('bcd3ef'); TEAR = hexc('9fc2ea')

def spiral_eye(ctx, ex, ey, k, f, blink=0.0, r=7.2, spin=1, fps=30, turns=2.4):
    """Dizzy eye: a white-lead disc with an ink spiral that turns slowly (about one turn in 2 s).
    k 0..1 fades it in over the pupil; blink 0..1 squashes it like the pupil (the caller draws the shut lid)."""
    k = clamp(k); bk = clamp(blink)
    if k <= 0.01 or bk >= 0.5: return
    rot = spin * 2 * math.pi * 0.5 * f / fps
    ctx.save(); ctx.translate(ex, ey); ctx.scale(1, 1 - bk)
    ctx.new_path(); ctx.arc(0, 0, r, 0, 6.3)
    ctx.set_source_rgba(*WL, k); ctx.fill_preserve()
    ctx.set_source_rgba(*INK, k); ctx.set_line_width(1.6); ctx.stroke()
    ctx.new_path(); n = 48
    for i in range(n + 1):
        u = i / n; a = rot + spin * u * turns * 2 * math.pi; rr = 0.6 + (r - 2.0) * u
        (ctx.move_to if i == 0 else ctx.line_to)(rr * math.cos(a), rr * math.sin(a))
    ctx.set_source_rgba(*INK, k); ctx.set_line_width(1.7); ctx.set_line_cap(cairo.LINE_CAP_ROUND); ctx.stroke()
    ctx.set_line_cap(cairo.LINE_CAP_BUTT); ctx.restore()

def _drop(ctx, x, y, r, col, a=1.0):
    """A cut-paper drop (sweat or tear): round bottom, pointed top, ink edge, white-lead glint."""
    ctx.new_path(); ctx.move_to(x, y - r * 2.1)
    ctx.curve_to(x + r * 0.4, y - r * 1.2, x + r, y - r * 0.5, x + r, y)
    ctx.arc(x, y, r, 0, math.pi); ctx.curve_to(x - r, y - r * 0.5, x - r * 0.4, y - r * 1.2, x, y - r * 2.1); ctx.close_path()
    ctx.set_source_rgba(*col, a); ctx.fill_preserve(); ctx.set_source_rgba(*INK, a); ctx.set_line_width(1.6); ctx.stroke()
    ctx.set_source_rgba(*WL, 0.9 * a); ctx.arc(x - r * 0.35, y - r * 0.2, r * 0.25, 0, 6.3); ctx.fill()

def _face_extras(ctx, hc, ex, ey, f, P):
    """Comedy and drama accents, all off by default: blush, sweat drop, tears (0..1 each)."""
    bl = clamp(P['blush'])
    if bl > 0:   # three short rose hatch strokes on the cheek
        ctx.set_source_rgba(*BLUSH, 0.9 * bl); ctx.set_line_width(2.4)
        for i in range(3):
            x0 = hc[0] + 10 + i * 6; ctx.move_to(x0, hc[1] + 16); ctx.line_to(x0 - 4, hc[1] + 22); ctx.stroke()
        ctx.set_source_rgba(*BLUSH, 0.35 * bl); ctx.arc(hc[0] + 18, hc[1] + 18, 11, 0, 6.3); ctx.fill()
    sw = clamp(P['sweat'])
    if sw > 0:   # one drop by the temple, sliding a little
        _drop(ctx, hc[0] - 6, hc[1] - 26 + 6 * sw + 2 * math.sin(f * 0.2), 4 + 3 * sw, SWEAT, sw)
    te = clamp(P['tear'])
    if te > 0:   # a tear wells under the eye, then runs down the cheek above 0.5
        run = clamp((te - 0.5) * 2)
        if run > 0:
            ctx.set_source_rgba(*TEAR, 0.75); ctx.set_line_width(3)
            ctx.move_to(ex - 1, ey + 7); ctx.curve_to(ex - 2, ey + 14, ex + 1, ey + 20, ex - 1, ey + 7 + 26 * run); ctx.stroke()
        _drop(ctx, ex - 1, ey + 8 + 26 * run, 2.5 + 2 * te, TEAR, clamp(te * 2))

def figure(ctx, x, y, s=1.0, face=1, pose=None, f=0, look=DEFAULT_LOOK):
    """Draw one articulated cutout figure. Returns world points: hand, handF, head, mouth, chest, feet."""
    L = look
    sleeve_n = L.sleeve or L.tunic; sleeve_f = L.sleeve_far or L.tunic_shade
    boot_f = L.boot_far or dark(L.boot, 1.2)
    P = dict(armN=(1.45, -0.15), armF=(1.6, -0.1), lean=0.0, head=0.0, legs=0.12,
             eye_glow=0.0, scarf=0.0, scarf_col=L.scarf, crouch=0.0,
             mouth=None, mouth_w=1.0, smile=0.0, blink=0.0, look=(0.0, 0.0), brow=0.0, brow_tilt=0.0,
             eyes=0.0, blush=0.0, sweat=0.0, tear=0.0, dizzy=0.0)
    if pose:
        P.update(pose)
        if 'eye_gold' in pose: P['eye_glow'] = pose['eye_gold']
    scarf_col = P['scarf_col']
    ctx.save(); ctx.translate(x, y); ctx.scale(s * face, s)
    ctx.rotate(P['lean'])
    hip = (0, -118 + 18 * P['crouch']); sh = (2, -222 + 18 * P['crouch'])
    def arm(a, far):
        e, h = limb(sh, a[0], 52, a[1], 50)
        sleeve = sleeve_f if far else sleeve_n
        shape(ctx, lambda: capsule(ctx, sh, e, 14), sleeve, rim=dark(sleeve, 0.8), rimw=4, lw=2.6)
        shape(ctx, lambda: capsule(ctx, e, h, 11), sleeve, rim=dark(sleeve, 0.8), rimw=4, lw=2.6)
        shape(ctx, lambda: (ctx.new_path(), ctx.arc(h[0], h[1], 11, 0, 6.3)), dark(L.skin, 0.85) if far else L.skin, lw=2.4)
        return h
    lg = P['legs']
    hf = arm(P['armF'], True)
    # far leg
    foot = (-26 - 20 * lg, 0)
    shape(ctx, lambda: capsule(ctx, hip, (foot[0], foot[1] - 10), 15), L.leg_far, rim=dark(L.leg_far, .8), rimw=4, lw=2.6)
    shape(ctx, lambda: (ctx.new_path(), ctx.save(), ctx.translate(foot[0] + 8, -6), ctx.scale(1.6, 0.8),
                        ctx.arc(0, 0, 12, 0, 6.3), ctx.restore()), boot_f, lw=2.4)
    # long hair falls behind everything above the far limbs
    hb = (4, -232)
    if L.hair_style == 'long':
        ctx.save(); ctx.translate(*hb); ctx.rotate(P['head'] * 0.5)
        def back_hair():
            ctx.new_path(); ctx.move_to(-30, -70); ctx.curve_to(-62, -40, -58, 10, -40, 34)
            ctx.curve_to(-24, 40, -6, 30, 4, 14); ctx.curve_to(10, -20, 0, -60, -30, -70); ctx.close_path()
        shape(ctx, back_hair, L.hair, rim=dark(L.hair, 0.7), rimw=4, lw=2.6)
        ctx.restore()
    # scarf tail (behind torso)
    sp = P['scarf']; ph = f * 0.18
    if scarf_col is not None:
        def scarf_tail():
            ctx.new_path(); bx, by = -14, -214
            pts = [(bx, by)]
            for i in range(1, 6):
                pts.append((bx - i * 16 * (0.6 + sp), by + i * (10 - 9 * sp) + math.sin(ph + i * 0.9) * (3 + 6 * sp)))
            top = pts; bot = [(px, py + 12 - i * 1.5) for i, (px, py) in enumerate(pts)][::-1]
            ctx.move_to(*top[0]); [ctx.line_to(*p) for p in top[1:]]; [ctx.line_to(*p) for p in bot]; ctx.close_path()
        shape(ctx, scarf_tail, scarf_col, rim=dark(scarf_col, 0.75), rimw=4, lw=2.4)
    cr = P['crouch']
    near_foot = (26 + 20 * lg, 0)
    def near_leg():
        shape(ctx, lambda: capsule(ctx, hip, (near_foot[0], near_foot[1] - 10), 16), L.leg, rim=L.leg_far, rimw=5, lw=2.6)
        shape(ctx, lambda: (ctx.new_path(), ctx.save(), ctx.translate(near_foot[0] + 8, -6), ctx.scale(1.6, 0.8),
                            ctx.arc(0, 0, 12, 0, 6.3), ctx.restore()), L.boot, lw=2.4)
    if L.garment == 'robe':
        near_leg()
        def tunic():
            sw = 8 * lg
            ctx.new_path(); ctx.move_to(sh[0] - 32, sh[1] + 4); ctx.curve_to(sh[0] - 10, sh[1] - 8, sh[0] + 14, sh[1] - 8, sh[0] + 34, sh[1] + 4)
            ctx.curve_to(50, -150, 58 + sw, -60, 62 + sw, -16); ctx.curve_to(30, -8, -30, -8, -60 - sw, -16)
            ctx.curve_to(-56 - sw, -60, -50, -150, sh[0] - 32, sh[1] + 4); ctx.close_path()
    else:
        def tunic():
            ctx.new_path(); ctx.move_to(sh[0] - 32, sh[1] + 4); ctx.curve_to(sh[0] - 10, sh[1] - 8, sh[0] + 14, sh[1] - 8, sh[0] + 34, sh[1] + 4)
            ctx.line_to(48, -92 + 14 * cr); ctx.curve_to(20, -84, -20, -84, -46, -92 + 14 * cr); ctx.close_path()
    shape(ctx, tunic, L.tunic, rim=L.tunic_shade, rimw=7, lw=3, hi=WL)
    ctx.save(); tunic(); ctx.clip()   # second cut shape for shade on back
    ctx.new_path(); ctx.move_to(-60, -260); ctx.line_to(-8, -260); ctx.curve_to(-24, -180, -6, -130, -16, -80)
    if L.garment == 'robe': ctx.line_to(-20, 0); ctx.line_to(-80, 0)
    ctx.line_to(-60, -80); ctx.close_path()
    ctx.set_source_rgb(*L.tunic_shade); ctx.fill(); ctx.restore()
    if L.belt is not None:
        shape(ctx, lambda: (ctx.new_path(), ctx.rectangle(-44, -132 + 14 * cr, 90, 12)), L.belt, lw=2.2)
    if L.garment != 'robe':
        near_leg()
    if scarf_col is not None:   # scarf wrap
        shape(ctx, lambda: (ctx.new_path(), ctx.save(), ctx.translate(2, -222), ctx.scale(1.0, 0.42), ctx.arc(0, 0, 34, 0, 6.3), ctx.restore()),
              scarf_col, rim=dark(scarf_col, 0.75), rimw=4, lw=2.6)
    # head
    ctx.save(); ctx.translate(4, -232); ctx.rotate(P['head'])
    hc = (2, -48)
    if L.hair_style == 'hood':
        def hood():
            ctx.new_path(); ctx.arc(hc[0] - 4, hc[1] - 2, 50, 0, 6.3)
        shape(ctx, hood, L.tunic_shade, rim=dark(L.tunic_shade, 0.8), rimw=5, lw=2.8)
    shape(ctx, lambda: (ctx.new_path(), ctx.arc(hc[0], hc[1], 38, 0, 6.3)), L.skin, rim=dark(L.skin, 0.88), rimw=5, lw=3)
    ctx.save(); ctx.arc(hc[0], hc[1], 38, 0, 6.3); ctx.clip()  # cheek shade cut + rose
    ctx.arc(hc[0] - 26, hc[1] + 8, 24, 0, 6.3); ctx.set_source_rgb(*dark(L.skin, 0.86)); ctx.fill()
    ctx.restore()
    if L.cheek is not None:
        ctx.set_source_rgba(*L.cheek, 0.85); ctx.arc(hc[0] + 18, hc[1] + 12, 8, 0, 6.3); ctx.fill()
    if L.beard:
        def beard():
            ctx.new_path(); ctx.move_to(hc[0] + 30, hc[1] + 12); ctx.curve_to(hc[0] + 34, hc[1] + 40, hc[0] + 10, hc[1] + 66, hc[0] - 6, hc[1] + 62)
            ctx.curve_to(hc[0] - 20, hc[1] + 50, hc[0] - 22, hc[1] + 30, hc[0] - 18, hc[1] + 18)
            ctx.curve_to(hc[0] - 4, hc[1] + 26, hc[0] + 16, hc[1] + 24, hc[0] + 30, hc[1] + 12); ctx.close_path()
        shape(ctx, beard, L.hair, rim=dark(L.hair, 0.75), rimw=4, lw=2.6, hi=WL, hiw=1.5)
    if L.hair_style in ('short', 'long'):
        def hair():
            ctx.new_path(); ctx.move_to(hc[0] + 30, hc[1] - 18)
            ctx.curve_to(hc[0] + 22, hc[1] - 52, hc[0] - 40, hc[1] - 56, hc[0] - 42, hc[1] - 8)
            ctx.curve_to(hc[0] - 44, hc[1] + 16, hc[0] - 30, hc[1] + 30, hc[0] - 20, hc[1] + 26)
            ctx.curve_to(hc[0] - 14, hc[1] + 6, hc[0] - 4, hc[1] - 6, hc[0] + 4, hc[1] - 10)
            ctx.curve_to(hc[0] + 10, hc[1] - 4, hc[0] + 20, hc[1] - 10, hc[0] + 30, hc[1] - 18); ctx.close_path()
        shape(ctx, hair, L.hair, rim=dark(L.hair, 0.7), rimw=4, lw=2.8)
        ctx.set_source_rgba(*L.hair_shine, 0.8); ctx.set_line_width(2); ctx.move_to(hc[0] - 20, hc[1] - 36)
        ctx.curve_to(hc[0] - 8, hc[1] - 44, hc[0] + 8, hc[1] - 42, hc[0] + 18, hc[1] - 34); ctx.stroke()
    elif L.hair_style == 'hood':
        def brim():
            ctx.new_path(); ctx.move_to(hc[0] + 34, hc[1] - 20); ctx.curve_to(hc[0] + 20, hc[1] - 50, hc[0] - 30, hc[1] - 54, hc[0] - 46, hc[1] - 10)
            ctx.line_to(hc[0] - 50, hc[1] + 30); ctx.curve_to(hc[0] - 30, hc[1] + 10, hc[0] - 10, hc[1] - 20, hc[0] + 34, hc[1] - 20); ctx.close_path()
        shape(ctx, brim, L.tunic, rim=L.tunic_shade, rimw=5, lw=2.8, hi=WL)
    ex, ey = hc[0] + 20, hc[1] - 2
    eg = P['eye_glow']; bk = clamp(P['blink'])
    lx, ly = P['look']
    if eg > 0:
        ctx.set_source_rgba(*L.eye_glow_col, eg * 0.9); ctx.arc(ex, ey, 9 + 3 * eg, 0, 6.3); ctx.fill()
        ctx.set_source_rgba(*INK, eg); ctx.set_line_width(1.6); ctx.arc(ex, ey, 9 + 3 * eg, 0, 6.3); ctx.stroke()
    ew = clamp(P['eyes']); dz = clamp(P['dizzy'])
    if ew > 0.05 and bk < 0.5 and dz < 0.99:   # wide eyes: white-lead ring around the pupil (shock, fear, a comic take)
        shape(ctx, lambda: ellipse(ctx, ex + lx * 0.5, ey + ly * 0.5, 6 + 4 * ew, (7 + 5 * ew) * (1 - bk)), WL, lw=1.8, alpha=1 - dz)
    if bk < 0.5:
        pa = 1.0 - dz                # dizzy: the spiral fades in over the pupil
        if pa > 0.01:
            ctx.save(); ctx.translate(ex + lx, ey + ly); ctx.scale(1, 1 - bk); ctx.arc(0, 0, 4.2, 0, 6.3); ctx.restore()
            ctx.set_source_rgba(*INK, pa); ctx.fill()
            ctx.set_source_rgba(*WL, pa); ctx.arc(ex + lx + 1.4, ey + ly - 1.6, 1.3, 0, 6.3); ctx.fill()
        spiral_eye(ctx, ex, ey, dz, f, bk, r=7.0)
    else:            # shut: a lid line curving down
        ctx.set_source_rgb(*INK); ctx.set_line_width(2.2); ctx.move_to(ex - 6, ey); ctx.curve_to(ex - 2, ey + 3, ex + 2, ey + 3, ex + 6, ey); ctx.stroke()
    br, bt = P['brow'], P['brow_tilt']
    ctx.set_source_rgb(*INK); ctx.set_line_width(2)
    ctx.move_to(ex - 8, ey - 12 - br + 4 * bt); ctx.line_to(ex + 8, ey - 13 - br - 4 * bt); ctx.stroke()
    mouth_pt = (hc[0] + 14, hc[1] + 22)
    _face_extras(ctx, hc, ex, ey, f, P)
    if L.mouth:
        _mouth(ctx, mouth_pt[0], mouth_pt[1], clamp(P['mouth'] or 0.0), P['mouth_w'], P['smile'], L)
    ctx.restore()
    hn = arm(P['armN'], False)
    ctx.restore()
    def tw(p):
        c, sn = math.cos(P['lean']), math.sin(P['lean'])
        px, py = p[0] * c - p[1] * sn, p[0] * sn + p[1] * c
        return (x + px * s * face, y + py * s)
    hr = P['head']
    def head_pt(q):   # point in head space -> world
        c, sn = math.cos(hr), math.sin(hr)
        return tw((4 + q[0] * c - q[1] * sn, -232 + q[0] * sn + q[1] * c))
    return dict(hand=tw(hn), handF=tw(hf), head=tw((4 + 22, -232 - 50)), mouth=head_pt(mouth_pt),
                chest=tw((2, -180)), feet=(x, y), top=tw((4, -232 - 90)))
