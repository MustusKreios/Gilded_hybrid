"""Gilded Cosmos Cutout: frame loop, paper grain, ffmpeg pipe, stills and contact sheets.

A story supplies one function draw(ctx, f) that paints frame f (an int) on a fresh surface,
and calls run(draw, n_frames). Command line (from the story file):
    python story.py stills OUTDIR 0 45 90 ...      PNG stills of chosen frames
    python story.py sheet OUT.png 0 45 90 ...      one contact sheet of chosen frames
    python story.py video OUT.mp4 [--from A --to B] [--workers 4] [--audio mix.wav]
"""
import os, subprocess, sys
import numpy as np
import cairo
from . import core

def render_frame(draw, f):
    """Paint frame f with draw(ctx, f), multiply the fixed paper grain, return RGB bytes."""
    core.init()
    W, H = core.W, core.H
    surf = cairo.ImageSurface(cairo.FORMAT_RGB24, W, H); ctx = cairo.Context(surf)
    ctx.set_line_join(cairo.LINE_JOIN_ROUND)
    draw(ctx, f)
    surf.flush()
    a = np.frombuffer(surf.get_data(), np.uint8).reshape(H, surf.get_stride() // 4, 4)[:, :W, [2, 1, 0]].astype(np.float32)
    a = np.clip(a * core.GRAIN, 0, 255).astype(np.uint8)
    return a.tobytes()

def frame_image(draw, f):
    from PIL import Image
    return Image.frombytes('RGB', (core.W, core.H), render_frame(draw, f))

def stills(draw, outdir, frames):
    os.makedirs(outdir, exist_ok=True)
    for f in frames:
        frame_image(draw, f).save(os.path.join(outdir, f'f{f:04d}.png'))
        print('still', f, flush=True)

def contact_sheet(draw, out, frames, cols=3, thumb_w=640, label=True):
    """One PNG grid of frames, labelled with frame number and time, for quick look checks."""
    from PIL import Image, ImageDraw
    th = int(thumb_w * core.H / core.W); rows = (len(frames) + cols - 1) // cols
    sheet = Image.new('RGB', (cols * thumb_w, rows * th), (12, 18, 53))
    d = ImageDraw.Draw(sheet)
    for i, f in enumerate(frames):
        im = frame_image(draw, f).resize((thumb_w, th), Image.LANCZOS)
        x, y = (i % cols) * thumb_w, (i // cols) * th
        sheet.paste(im, (x, y))
        if label:
            t = f'f{f}  {f / core.FPS:.2f}s'
            d.rectangle([x + 6, y + 6, x + 12 + 7 * len(t), y + 24], fill=(20, 14, 8)); d.text((x + 10, y + 9), t, fill=(244, 236, 214))
    sheet.save(out); print('sheet', out, flush=True)
    return out

class _Job:   # picklable wrapper so workers can render
    def __init__(self, draw): self.draw = draw
    def __call__(self, f): return render_frame(self.draw, f)

def video(draw, out, frames, workers=4, audio=None, crf=17):
    """Pipe frames to ffmpeg (H.264, yuv420p, faststart). Optional audio file is muxed in (AAC)."""
    W, H, FPS = core.W, core.H, core.FPS
    cmd = ['ffmpeg', '-y', '-loglevel', 'error', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-']
    if audio: cmd += ['-i', audio, '-c:a', 'aac', '-b:a', '192k', '-shortest']
    else: cmd += ['-an']
    cmd += ['-c:v', 'libx264', '-preset', 'slow', '-crf', str(crf), '-pix_fmt', 'yuv420p', '-movflags', '+faststart', out]
    p = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    frames = list(frames)
    if workers > 1:
        import multiprocessing as mp
        with mp.Pool(workers, initializer=core.init) as pool:
            for i, b in enumerate(pool.imap(_Job(draw), frames, chunksize=4)):
                p.stdin.write(b)
                if i % 60 == 0: print('frame', frames[i], flush=True)
    else:
        for i, f in enumerate(frames):
            p.stdin.write(render_frame(draw, f))
            if i % 60 == 0: print('frame', f, flush=True)
    p.stdin.close(); p.wait(); print('done', p.returncode, out, flush=True)
    return p.returncode

def run(draw, n_frames, argv=None):
    """Command-line entry point for a story file (see module docstring)."""
    argv = list(sys.argv[1:] if argv is None else argv)
    if not argv:
        print(__doc__); return
    mode = argv.pop(0)
    def opt(name, default=None, cast=str):
        if name in argv:
            i = argv.index(name); v = argv[i + 1]; del argv[i:i + 2]; return cast(v)
        return default
    if mode == 'stills':
        stills(draw, argv[0], [int(a) for a in argv[1:]] or [0, n_frames // 2, n_frames - 1])
    elif mode == 'sheet':
        frames = [int(a) for a in argv[1:]] or list(range(0, n_frames, max(1, n_frames // 9)))[:9]
        contact_sheet(draw, argv[0], frames)
    elif mode == 'video':
        a = opt('--from', 0, int); b = opt('--to', n_frames, int); w = opt('--workers', 4, int); au = opt('--audio')
        sys.exit(video(draw, argv[0], range(a, b), workers=w, audio=au))
    else:
        print(__doc__)
