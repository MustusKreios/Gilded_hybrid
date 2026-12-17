"""Check that this computer can render the kit: Python packages, FFmpeg, fonts.
    python3 tools/check_setup.py"""
import importlib, shutil, subprocess
ok = True
for mod in ('cairo', 'numpy', 'PIL'):
    try: importlib.import_module(mod); print('ok   ', mod)
    except Exception as e: ok = False; print('MISSING', mod, '-> pip install -r requirements.txt')
for tool in ('ffmpeg', 'ffprobe'):
    p = shutil.which(tool); print('ok   ' if p else 'MISSING', tool, p or '-> install FFmpeg'); ok &= bool(p)
for fam in ('IM FELL English', 'Uncial Antiqua', 'DejaVu Sans'):
    try:
        got = subprocess.run(['fc-match', fam], capture_output=True, text=True).stdout.strip()
        hit = fam.split()[0].lower() in got.lower()
        print('ok   ' if hit else 'MISSING', fam, '->', got if hit else 'install the font from fonts/ (or your OS font folder)')
        ok &= hit
    except FileNotFoundError:
        print('?    ', fam, '(fc-match not found; on Windows or macOS install fonts/ by double-clicking the .ttf files)')
print('\nready to render' if ok else '\nfix the MISSING lines above')

# 3D layer (Gilded Hybrid)
try:
    import moderngl
    try:
        ctx = moderngl.create_standalone_context()
    except Exception:
        ctx = moderngl.create_standalone_context(backend='egl')
    print('ok    moderngl, OpenGL', ctx.info.get('GL_VERSION', '?'))
    ctx.release()
except Exception as e:
    print('MISSING moderngl or OpenGL ->', e, '(pip install -r requirements.txt; on Linux servers also install EGL)')

# Voice (Kokoro TTS), captions and sound
import os
PACK = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
for mod in ('kokoro_onnx', 'soundfile'):
    try: importlib.import_module(mod); print('ok   ', mod)
    except Exception: print('MISSING', mod, '-> pip install -r requirements.txt')
kdir = os.environ.get('KOKORO_DIR', os.path.join(PACK, 'models', 'kokoro'))
for f in ('kokoro-v1.0.onnx', 'voices-v1.0.bin'):
    p = os.path.join(kdir, f)
    print('ok   ' if os.path.isfile(p) else 'MISSING', 'Kokoro model', f, '' if os.path.isfile(p) else '-> download it into ' + kdir + ' (README step 6)')
font = os.path.join(PACK, 'fonts', 'inter', 'Inter-Black.otf')
print('ok   ' if os.path.isfile(font) else 'MISSING', 'caption font Inter Black', '' if os.path.isfile(font) else '-> fonts/inter/Inter-Black.otf')
if shutil.which('ffmpeg'):
    flt = subprocess.run(['ffmpeg', '-hide_banner', '-filters'], capture_output=True, text=True).stdout
    has = ' subtitles ' in flt
    print('ok   ' if has else 'MISSING', 'FFmpeg subtitles filter (libass)', '' if has else '-> use a full FFmpeg build (gyan.dev "full" on Windows)')
try:
    import scipy; print('ok    scipy (optional, faster mixing)')
except Exception:
    print('-    scipy not installed (optional; the mix still works)')
