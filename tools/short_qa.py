"""Frame-by-frame check of a finished Gilded Hybrid short (adapted from the frame-QA script in
mromidev/claude-animated-shorts, MIT licence; see THIRD_PARTY_NOTICES.md).

Reads every frame and the mix, then writes <outdir>/report.md and 2 s contact sheets
(frame numbers burned in for the reviewer only):
  specs, loudness (target about -14 LUFS, peak under -1 dBFS), silences, black / unplanned white /
  frozen frames, pops (one-frame jumps), how much of the short holds still, per-shot luma and colour.

Usage: python3 tools/short_qa.py <video.mp4> <outdir> [shots.json]
  shots.json: {"shots": [{"id": 1, "a": 0, "b": 130}, ...], "flash": [130, 134], "xfade": [[1131, 1137]]}
  Frames inside a planned flash or crossfade, and the first frame of each shot, are not flagged.
"""
import json, os, subprocess, sys
import numpy as np
from PIL import Image, ImageDraw


def run(*a):
    return subprocess.run(a, capture_output=True, text=True)


def main(vid, out, meta):
    shots = meta.get('shots', [])
    planned = set()
    spans = list(meta.get('xfade', [])) + list(meta.get('planned', []))
    if 'flash' in meta:
        spans.append(meta['flash'])
    for a, b in spans:
        planned.update(range(a - 1, b + 1))
    for s in shots:
        planned.update((s['a'] - 1, s['a']))
    os.makedirs(out, exist_ok=True)
    R = []

    pr = json.loads(run('ffprobe', '-v', 'error', '-show_entries',
                        'stream=codec_type,codec_name,width,height,r_frame_rate,nb_frames,sample_rate,channels'
                        ':format=duration', '-of', 'json', vid).stdout)
    v = next(s for s in pr['streams'] if s['codec_type'] == 'video')
    au = [s for s in pr['streams'] if s['codec_type'] == 'audio']
    aud = ', '.join(f"{s['codec_name']} {s['sample_rate']} Hz {s['channels']}ch" for s in au) or 'NONE'
    R.append(f"SPECS {v['width']}x{v['height']} {v['r_frame_rate']} fps, {v.get('nb_frames')} frames, "
             f"{float(pr['format']['duration']):.3f} s; audio: {aud}")
    if int(v['width']) * 16 != int(v['height']) * 9:
        R.append('  WARNING: not 9:16')
    if au:
        e = run('ffmpeg', '-i', vid, '-map', '0:a:0', '-af', 'ebur128=peak=true', '-f', 'null', '-').stderr
        tail = e[e.rfind('Summary:'):]
        R.append('LOUDNESS ' + ' | '.join(l.strip() for l in tail.splitlines()
                                          if l.strip().startswith(('I:', 'LRA:', 'Peak:'))))
        e = run('ffmpeg', '-i', vid, '-map', '0:a:0', '-af', 'silencedetect=n=-45dB:d=0.3', '-f', 'null', '-').stderr
        R.append('SILENCES ' + ('; '.join(l.split('] ')[-1] for l in e.splitlines() if 'silence_' in l) or 'none'))

    W, H = 180, 320
    raw = subprocess.run(['ffmpeg', '-v', 'error', '-i', vid, '-vf', f'scale={W}:{H}:flags=area',
                          '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-'], capture_output=True).stdout
    F = np.frombuffer(raw, np.uint8).reshape(-1, H, W, 3)
    n = len(F)
    f32 = F.astype(np.float32) / 255
    luma = f32 @ np.array([0.2126, 0.7152, 0.0722], np.float32)
    mx, mn = f32.max(-1), f32.min(-1)
    sat = np.where(mx > 0.06, (mx - mn) / np.maximum(mx, 1e-6), 0)
    L = luma.reshape(n, -1)
    st = {'mean': L.mean(1), 'std': L.std(1), 'p2': np.percentile(L, 2, 1),
          'p98': np.percentile(L, 98, 1), 'sat': sat.reshape(n, -1).mean(1)}
    diff = np.abs(np.diff(F.astype(np.int16), axis=0)).mean(axis=(1, 2, 3))
    med = np.array([np.median(diff[max(0, i - 8):i + 9]) for i in range(len(diff))])
    pops = [i + 1 for i in range(len(diff)) if diff[i] > 3 * med[i] + 1.0 and (i + 1) not in planned]
    black = [i for i in range(n) if st['mean'][i] < 0.04]
    white = [i for i in range(n) if st['mean'][i] > 0.93 and i not in planned]
    frozen, r0 = [], None
    for i in range(len(diff)):
        if diff[i] < 0.02:
            r0 = i if r0 is None else r0
        else:
            if r0 is not None and i - r0 >= 12:
                frozen.append((r0, i))
            r0 = None
    R.append(f'FRAMES {n}; black {black[:20]}; unplanned white {white[:20]}; frozen spans >=12f {frozen[:20]}')
    R.append(f'POPS (frame jumps > 3x the local median, outside planned cuts): {pops[:40]}')
    R.append(f'MOTION mean diff {diff.mean():.2f}; held frames (diff<0.3) {int((diff < 0.3).sum())} '
             f'({(diff < 0.3).mean() * 100:.0f}%)')
    R.append('\nPER SHOT  (luma mean / std / p2 / p98 / saturation, medians over the shot)')
    for s in shots or [{'id': 0, 'a': 0, 'b': n}]:
        a, b = s['a'], min(s['b'], n)
        if a < b:
            R.append(f"  shot {s['id']:>2} f{a}-{b - 1}: "
                     + ' / '.join(f'{np.median(st[k][a:b]):.3f}' for k in ('mean', 'std', 'p2', 'p98', 'sat')))
    np.savez(os.path.join(out, 'perframe.npz'), diff=diff, **st)

    cw, ch = 108, 192
    for k in range(0, n, 60):
        S = Image.new('RGB', (cw * 10, ch * 6), 'black')
        d = ImageDraw.Draw(S)
        for j in range(min(60, n - k)):
            x, y = (j % 10) * cw, (j // 10) * ch
            S.paste(Image.fromarray(F[k + j]).resize((cw, ch)), (x, y))
            d.rectangle([x, y, x + 34, y + 12], fill='black')
            d.text((x + 2, y + 1), str(k + j), fill='yellow')
        S.save(os.path.join(out, f'sheet_{k:04d}.jpg'), quality=85)
    with open(os.path.join(out, 'report.md'), 'w', encoding='utf-8') as fh:
        fh.write('\n'.join(R) + '\n')
    print('\n'.join(R))


if __name__ == '__main__':
    if len(sys.argv) < 3:
        sys.exit(__doc__)
    main(sys.argv[1], sys.argv[2], json.load(open(sys.argv[3])) if len(sys.argv) > 3 else {})
