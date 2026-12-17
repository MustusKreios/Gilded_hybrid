"""Front view for the Gilded cutout rig: the figure faces the camera, like 2.5D stickman Shorts.

figure_front() takes the same arguments, pose keys and Look as gcc.rig.figure() and returns the same
named points, so acting.py, lipsync.py and the standees work unchanged. Rig space: feet at (0, 0),
about 330 px tall at s=1, y up is negative.

How the side-view pose keys read from the front:
  armN, armF   the same (shoulder angle, elbow bend). The near arm (armN) is on the side the figure
               'faces' (face=+1: screen right), the far arm on the other side. A forward reach in the
               side view becomes an arm held out sideways; 'heart', 'think' and 'arms_crossed' bring the
               hand across the chest.
  legs         walk: the feet lift in turn and the body bobs, which is how a walk reads from the front.
  look         pupils (both eyes). With no look key, the eyes glance a little toward `face`.
  head, lean, crouch, mouth, mouth_w, smile, blink, brow, brow_tilt, eyes, eye_glow, blush, sweat,
  tear, scarf, dizzy: as in the side view (dizzy: spiral eyes that turn, the left and right eye spin
               opposite ways; they still blink).
"""
import math
import cairo
from gcc.core import (INK, WL, shape, capsule, limb, ellipse, dark, clamp)
from gcc.rig import DEFAULT_LOOK, _mouth, _drop, BLUSH, SWEAT, TEAR
from . import faces as _faces
try:
    from gcc.rig import spiral_eye
except ImportError:          # an older engine without the dizzy eyes: draw them here
    import cairo as _cairo
    def spiral_eye(ctx, ex, ey, k, f, blink=0.0, r=7.2, spin=1, fps=30, turns=2.4):
        k = clamp(k); bk = clamp(blink)
        if k <= 0.01 or bk >= 0.5: return
        rot = spin * 2 * math.pi * 0.5 * f / fps
        ctx.save(); ctx.translate(ex, ey); ctx.scale(1, 1 - bk)
        ctx.new_path(); ctx.arc(0, 0, r, 0, 6.3); ctx.set_source_rgba(*WL, k); ctx.fill_preserve()
        ctx.set_source_rgba(*INK, k); ctx.set_line_width(1.6); ctx.stroke(); ctx.new_path()
        for i in range(49):
            u = i / 48; a = rot + spin * u * turns * 2 * math.pi; rr = 0.6 + (r - 2.0) * u
            (ctx.move_to if i == 0 else ctx.line_to)(rr * math.cos(a), rr * math.sin(a))
        ctx.set_source_rgba(*INK, k); ctx.set_line_width(1.7); ctx.set_line_cap(_cairo.LINE_CAP_ROUND); ctx.stroke()
        ctx.set_line_cap(_cairo.LINE_CAP_BUTT); ctx.restore()

HEAD_C = (0, -280); HEAD_R = 40
SHOULDER_Y = -218; SHOULDER_X = 34
HIP_Y = -118; HIP_X = 15

def _eye(ctx, ex, ey, P, L, lx, ly, f=0, spin=1):
    eg = P['eye_glow']; bk = clamp(P['blink']); ew = clamp(P['eyes']); dz = clamp(P['dizzy'])
    if eg > 0:
        ctx.set_source_rgba(*L.eye_glow_col, eg * 0.9); ctx.arc(ex, ey, 9 + 3 * eg, 0, 6.3); ctx.fill()
        ctx.set_source_rgba(*INK, eg); ctx.set_line_width(1.6); ctx.arc(ex, ey, 9 + 3 * eg, 0, 6.3); ctx.stroke()
    OPEN = 0.75                      # below this the eye is open or half-lidded; the study's blink has half-lid frames
    if ew > 0.05 and bk < OPEN and dz < 0.99:
        shape(ctx, lambda: ellipse(ctx, ex + lx * 0.5, ey + ly * 0.5, 6 + 4 * ew, (7 + 5 * ew) * (1 - bk)), WL, lw=1.8, alpha=1 - dz)
    if bk < OPEN:
        pa = 1.0 - dz                # dizzy: the spiral fades in over the pupil
        if pa > 0.01:
            ctx.save(); ctx.translate(ex + lx, ey + ly + 2.3 * bk); ctx.scale(1, 1 - bk); ctx.arc(0, 0, 4.6, 0, 6.3); ctx.restore()
            ctx.set_source_rgba(*INK, pa); ctx.fill()
            if bk < 0.3: ctx.set_source_rgba(*WL, pa); ctx.arc(ex + lx + 1.5, ey + ly - 1.7, 1.4, 0, 6.3); ctx.fill()
        if bk > 0.25 and pa > 0.01:  # the upper lid: an ink line across the top of the eye
            ly0 = ey - 4.6 + 6.0 * bk
            ctx.set_source_rgba(*INK, pa); ctx.set_line_width(2.2)
            ctx.move_to(ex - 6.5, ly0 + 0.5); ctx.curve_to(ex - 2, ly0 - 1.6, ex + 2, ly0 - 1.6, ex + 6.5, ly0 + 0.5); ctx.stroke()
        spiral_eye(ctx, ex, ey, dz, f, bk, r=8.0, spin=spin)
    else:
        ctx.set_source_rgb(*INK); ctx.set_line_width(2.2)
        ctx.move_to(ex - 6, ey); ctx.curve_to(ex - 2, ey + 3, ex + 2, ey + 3, ex + 6, ey); ctx.stroke()

def figure_front(ctx, x, y, s=1.0, face=1, pose=None, f=0, look=DEFAULT_LOOK):
    """Draw one cutout figure facing the camera. Same pose keys and return points as rig.figure()."""
    L = look
    sleeve_n = L.sleeve or L.tunic; sleeve_f = L.sleeve_far or L.tunic_shade
    boot_f = L.boot_far or dark(L.boot, 1.2)
    P = dict(armN=(1.45, -0.15), armF=(1.6, -0.1), lean=0.0, head=0.0, legs=0.0,
             eye_glow=0.0, scarf=0.0, scarf_col=L.scarf, crouch=0.0,
             mouth=None, mouth_w=1.0, smile=0.0, blink=0.0, look=None, brow=0.0, brow_tilt=0.0,
             eyes=0.0, blush=0.0, sweat=0.0, tear=0.0, dizzy=0.0)
    if pose:
        P.update(pose)
        if 'eye_gold' in pose: P['eye_glow'] = pose['eye_gold']
    sd = 1 if face >= 0 else -1          # the near (gesturing) arm is on this side of the screen
    cr = P['crouch']; lg = P['legs']
    ctx.save(); ctx.translate(x, y); ctx.scale(s, s)
    ctx.rotate(P['lean'] * 0.5 * sd)     # from the front a lean reads as a small sway toward the near side
    dy = 18 * cr
    hipL = (-HIP_X, HIP_Y + dy); hipR = (HIP_X, HIP_Y + dy)
    shL = (-SHOULDER_X, SHOULDER_Y + dy); shR = (SHOULDER_X, SHOULDER_Y + dy)
    # walk from the front: the feet lift in turn, the nearer foot grows a little
    liftR = 14 * clamp(lg / 0.6, 0, 1); liftL = 14 * clamp(-lg / 0.6, 0, 1)
    footL = (-20 - 4 * cr, -liftL); footR = (20 + 4 * cr, -liftR)
    sclL = 1.0 - 0.08 * clamp(lg / 0.6, -1, 1); sclR = 1.0 + 0.08 * clamp(lg / 0.6, -1, 1)

    def arm(a, side, far):
        a1, bend = a
        a1 = min(a1, 1.42)                 # a resting arm hangs a little away from the body
        sh = shR if side > 0 else shL
        e, h = limb((0, 0), a1, 50, bend, 48)
        e = (sh[0] + side * e[0], sh[1] + e[1]); h = (sh[0] + side * h[0], sh[1] + h[1])
        sleeve = sleeve_f if far else sleeve_n
        shape(ctx, lambda: capsule(ctx, sh, e, 13), sleeve, rim=dark(sleeve, 0.8), rimw=4, lw=2.6)
        shape(ctx, lambda: capsule(ctx, e, h, 10.5), sleeve, rim=dark(sleeve, 0.8), rimw=4, lw=2.6)
        shape(ctx, lambda: (ctx.new_path(), ctx.arc(h[0], h[1], 10.5, 0, 6.3)), dark(L.skin, 0.9) if far else L.skin, lw=2.4)
        return h

    def leg(hip, foot, col, rim, boot, k):
        shape(ctx, lambda: capsule(ctx, hip, (foot[0], foot[1] - 10), 15), col, rim=rim, rimw=5, lw=2.6)
        shape(ctx, lambda: ellipse(ctx, foot[0] + (4 if foot[0] > 0 else -4), foot[1] - 5, 15 * k, 9 * k), boot, lw=2.4)

    FC = getattr(L, 'face', None)
    hstyle = FC.hair if (FC is not None and FC.hair is not None) else L.hair_style
    # long hair falls behind the shoulders
    if FC is not None and hstyle == 'long':
        _faces.back_hair(ctx, HEAD_C[0], HEAD_C[1] + dy, FC, L, sd)
    elif L.hair_style == 'long':
        def back_hair():
            cx, cy = HEAD_C[0], HEAD_C[1] + dy
            ctx.new_path(); ctx.move_to(cx - 44, cy - 10)
            ctx.curve_to(cx - 52, cy + 40, cx - 50, cy + 80, cx - 38, cy + 96)
            ctx.line_to(cx + 38, cy + 96); ctx.curve_to(cx + 50, cy + 80, cx + 52, cy + 40, cx + 44, cy - 10)
            ctx.curve_to(cx + 40, cy - 60, cx - 40, cy - 60, cx - 44, cy - 10); ctx.close_path()
        shape(ctx, back_hair, L.hair, rim=dark(L.hair, 0.7), rimw=4, lw=2.6)
    # legs (a robe covers them down to the ankles)
    leg(hipL, footL, L.leg_far, dark(L.leg_far, 0.8), boot_f, sclL)
    leg(hipR, footR, L.leg, L.leg_far, L.boot, sclR)
    # neck
    shape(ctx, lambda: capsule(ctx, (0, SHOULDER_Y + dy + 4), (0, HEAD_C[1] + dy + 30), 11), dark(L.skin, 0.88), lw=2.4)
    # body
    if L.garment == 'robe':
        def body():
            ctx.new_path(); ctx.move_to(shL[0] + 2, shL[1] - 2)
            ctx.curve_to(-12, shL[1] - 10, 12, shR[1] - 10, shR[0] - 2, shR[1] - 2)
            ctx.curve_to(46, -150, 54, -60, 58, -14); ctx.curve_to(20, -6, -20, -6, -58, -14)
            ctx.curve_to(-54, -60, -46, -150, shL[0] + 2, shL[1] - 2); ctx.close_path()
    else:
        def body():
            ctx.new_path(); ctx.move_to(shL[0] + 2, shL[1] - 2)
            ctx.curve_to(-12, shL[1] - 10, 12, shR[1] - 10, shR[0] - 2, shR[1] - 2)
            ctx.line_to(46, -92 + 14 * cr); ctx.curve_to(18, -84, -18, -84, -46, -92 + 14 * cr); ctx.close_path()
    shape(ctx, body, L.tunic, rim=L.tunic_shade, rimw=7, lw=3, hi=WL)
    ctx.save(); body(); ctx.clip()       # the far side of the body in shade: one flat cut
    far_x = -sd * 60
    ctx.new_path(); ctx.move_to(far_x, -260); ctx.line_to(-sd * 22, -260)
    ctx.curve_to(-sd * 30, -180, -sd * 20, -130, -sd * 28, -60); ctx.line_to(-sd * 30, 0); ctx.line_to(far_x, 0); ctx.close_path()
    ctx.set_source_rgb(*L.tunic_shade); ctx.fill(); ctx.restore()
    # a centre seam of white-lead dots down the front
    ctx.set_source_rgba(*WL, 0.8)
    for i in range(4):
        ctx.arc(0, SHOULDER_Y + dy + 22 + i * 22, 2.0, 0, 6.3); ctx.fill()
    if L.belt is not None:
        shape(ctx, lambda: (ctx.new_path(), ctx.rectangle(-44, -132 + 14 * cr, 88, 12)), L.belt, lw=2.2)
    if L.garment == 'robe':               # feet peek out under the hem
        for ft, b, k in ((footL, boot_f, sclL), (footR, L.boot, sclR)):
            shape(ctx, lambda ft=ft, k=k: ellipse(ctx, ft[0] + (4 if ft[0] > 0 else -4), ft[1] - 5, 15 * k, 9 * k), b, lw=2.4)
    scarf_col = P['scarf_col']
    if scarf_col is not None:
        shape(ctx, lambda: (ctx.new_path(), ctx.save(), ctx.translate(0, SHOULDER_Y + dy + 2), ctx.scale(1.0, 0.40),
                            ctx.arc(0, 0, 36, 0, 6.3), ctx.restore()), scarf_col, rim=dark(scarf_col, 0.75), rimw=4, lw=2.6)
        sw = math.sin(f * 0.18) * (2 + 5 * P['scarf'])
        def tail():
            bx, by = -sd * 14, SHOULDER_Y + dy + 8
            ctx.new_path(); ctx.move_to(bx - 7, by); ctx.line_to(bx + 7, by)
            ctx.line_to(bx + 9 + sw, by + 52); ctx.line_to(bx - 7 + sw, by + 56); ctx.close_path()
        shape(ctx, tail, scarf_col, rim=dark(scarf_col, 0.75), rimw=3, lw=2.4)
    # arms: the far arm first, the near arm over the body
    hf = arm(P['armF'], -sd, True)
    # head
    ctx.save(); ctx.translate(HEAD_C[0], HEAD_C[1] + dy + 36); ctx.rotate(P['head']); ctx.translate(0, -36)
    hc = (0, 0); R = HEAD_R
    if FC is not None:
        info = _faces.draw_head(ctx, P, L, FC, sd, f, _eye,
                                lambda my: _mouth(ctx, 0, my, clamp(P['mouth'] or 0.0), P['mouth_w'] * FC.mouth_w, P['smile'], L))
        R = info['b']; mouth_pt = (info['mouth'][0], info['mouth'][1]); gap = info['eye_gap']; eyy = info['eye_y']
        bl = clamp(P['blush'])
        if bl > 0:
            for cx in (-gap - 7, gap + 7):
                ctx.set_source_rgba(*BLUSH, 0.4 * bl); ctx.arc(cx, eyy + 15, 11, 0, 6.3); ctx.fill()
        sw_ = clamp(P['sweat'])
        if sw_ > 0: _drop(ctx, sd * (info['a'] - 8), -22 + 6 * sw_ + 2 * math.sin(f * 0.2), 4 + 3 * sw_, SWEAT, sw_)
        te = clamp(P['tear'])
        if te > 0:
            run = clamp((te - 0.5) * 2)
            for ex in (-gap, gap):
                if run > 0:
                    ctx.set_source_rgba(*TEAR, 0.75); ctx.set_line_width(3)
                    ctx.move_to(ex, eyy + 7); ctx.curve_to(ex - 1, eyy + 14, ex + 1, eyy + 20, ex, eyy + 7 + 24 * run); ctx.stroke()
                _drop(ctx, ex, eyy + 9 + 24 * run, 2.5 + 2 * te, TEAR, clamp(te * 2))
        head_a, head_b = info['a'], info['b']
    else:
        mouth_pt, head_a, head_b = _classic_head(ctx, P, L, sd, f, R)
    ctx.restore()
    hn = arm(P['armN'], sd, False)
    ctx.restore()
    return _points(x, y, s, P, sd, dy, hn, hf, mouth_pt, R, head_a, head_b)

def _classic_head(ctx, P, L, sd, f, R):
    """The original round Gilded head (used when the Look has no Face)."""
    if L.hair_style == 'hood':
        shape(ctx, lambda: (ctx.new_path(), ctx.arc(0, 2, R + 12, 0, 6.3)), L.tunic_shade, rim=dark(L.tunic_shade, 0.8), rimw=5, lw=2.8)
    shape(ctx, lambda: (ctx.new_path(), ctx.arc(0, 0, R, 0, 6.3)), L.skin, rim=dark(L.skin, 0.88), rimw=5, lw=3)
    ctx.save(); ctx.arc(0, 0, R, 0, 6.3); ctx.clip()   # one shade cut on the far side of the face
    ctx.arc(-sd * (R + 18), 10, R * 0.95, 0, 6.3); ctx.set_source_rgb(*dark(L.skin, 0.86)); ctx.fill()
    ctx.restore()
    if L.cheek is not None:
        for cx in (-22, 22):
            ctx.set_source_rgba(*L.cheek, 0.85); ctx.arc(cx, 13, 7.5, 0, 6.3); ctx.fill()
    if L.beard:
        def beard():
            ctx.new_path(); ctx.move_to(-30, 8); ctx.curve_to(-32, 40, -14, 62, 0, 64)
            ctx.curve_to(14, 62, 32, 40, 30, 8); ctx.curve_to(18, 36, -18, 36, -30, 8); ctx.close_path()
        shape(ctx, beard, L.hair, rim=dark(L.hair, 0.75), rimw=4, lw=2.6, hi=WL, hiw=1.5)
    if L.hair_style in ('short', 'long'):
        def hair():   # a cap of hair with a fringe swept toward the near side
            ctx.new_path(); ctx.move_to(-sd * (R + 3), 8)
            ctx.curve_to(-sd * (R + 6), -R - 32, sd * (R + 6), -R - 32, sd * (R + 3), 8)
            ctx.curve_to(sd * (R - 6), -4, sd * 30, -14, sd * 16, -17)
            ctx.curve_to(sd * 4, -12, -sd * 10, -20, -sd * 22, -16)
            ctx.curve_to(-sd * 32, -12, -sd * (R - 4), -4, -sd * (R + 3), 8)
            ctx.close_path()
        shape(ctx, hair, L.hair, rim=dark(L.hair, 0.7), rimw=4, lw=2.8)
        ctx.set_source_rgba(*L.hair_shine, 0.8); ctx.set_line_width(2)
        ctx.move_to(-sd * 20, -32); ctx.curve_to(-sd * 6, -40, sd * 8, -40, sd * 20, -33); ctx.stroke()
    elif L.hair_style == 'hood':
        def brim():
            ctx.new_path(); ctx.move_to(-R - 8, 14); ctx.curve_to(-R - 6, -R - 8, R + 6, -R - 8, R + 8, 14)
            ctx.curve_to(R - 2, -14, -R + 2, -14, -R - 8, 14); ctx.close_path()
        shape(ctx, brim, L.tunic, rim=L.tunic_shade, rimw=5, lw=2.8, hi=WL)
    # eyes, brows, nose, mouth
    lk = P['look'] if P['look'] is not None else (1.2 * sd, 0.0)
    lx, ly = lk
    for ex in (-15, 15):
        _eye(ctx, ex, -2, P, L, lx, ly, f, spin=1 if ex < 0 else -1)
    br, bt = P['brow'], P['brow_tilt']
    ctx.set_source_rgb(*INK); ctx.set_line_width(2.2)
    for side in (-1, 1):        # brow_tilt + : the inner ends go down (anger), - : worry
        ex = 15 * side
        ctx.move_to(ex - 7 * side, -15 - br + 4 * bt); ctx.line_to(ex + 7 * side, -16 - br - 3 * bt); ctx.stroke()
    ctx.set_source_rgba(*dark(L.skin, 0.62), 0.9); ctx.set_line_width(1.8)
    ctx.move_to(sd * 1.5, 4); ctx.curve_to(sd * 4, 9, sd * 2, 11, -sd * 1.5, 11); ctx.stroke()   # a small nose
    bl = clamp(P['blush'])
    if bl > 0:
        for cx in (-22, 22):
            ctx.set_source_rgba(*BLUSH, 0.4 * bl); ctx.arc(cx, 13, 11, 0, 6.3); ctx.fill()
    sw_ = clamp(P['sweat'])
    if sw_ > 0: _drop(ctx, sd * 32, -22 + 6 * sw_ + 2 * math.sin(f * 0.2), 4 + 3 * sw_, SWEAT, sw_)
    te = clamp(P['tear'])
    if te > 0:
        run = clamp((te - 0.5) * 2)
        for ex in (-15, 15):
            if run > 0:
                ctx.set_source_rgba(*TEAR, 0.75); ctx.set_line_width(3)
                ctx.move_to(ex, 5); ctx.curve_to(ex - 1, 12, ex + 1, 18, ex, 5 + 24 * run); ctx.stroke()
            _drop(ctx, ex, 7 + 24 * run, 2.5 + 2 * te, TEAR, clamp(te * 2))
    mouth_pt = (0, 22)
    if L.mouth:
        _mouth(ctx, mouth_pt[0], mouth_pt[1], clamp(P['mouth'] or 0.0), P['mouth_w'], P['smile'], L)
    return mouth_pt, R, R

def _points(x, y, s, P, sd, dy, hn, hf, mouth_pt, R, head_a, head_b):
    lean = P['lean'] * 0.5 * sd
    def tw(p):
        c, sn = math.cos(lean), math.sin(lean)
        return (x + (p[0] * c - p[1] * sn) * s, y + (p[0] * sn + p[1] * c) * s)
    hr = P['head']; pivot = (HEAD_C[0], HEAD_C[1] + dy + 36)
    def head_pt(q):
        c, sn = math.cos(hr), math.sin(hr)
        qx, qy = q[0], q[1] - 36
        return tw((pivot[0] + qx * c - qy * sn, pivot[1] + qx * sn + qy * c))
    return dict(hand=tw(hn), handF=tw(hf), head=head_pt((0, -8)), mouth=head_pt(mouth_pt),
                chest=tw((0, -180)), feet=(x, y), top=head_pt((0, -R - 8)),
                head_a=float(head_a), head_b=float(head_b))
