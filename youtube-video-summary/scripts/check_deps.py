#!/usr/bin/env python3
"""Check that everything the skill needs is installed, and say how to fix what is missing.

Usage: python check_deps.py
Exit code 0 means subtitles and screenshots will work. faster-whisper is
optional: it is only needed for videos that have no subtitles.
"""
import re
import shutil
import subprocess
import sys

ok = True


def line(status, name, detail):
    print(f"{status:7} {name:16} {detail}")


if sys.version_info < (3, 10):
    ok = False
    line("MISSING", "Python 3.10+", f"this is {sys.version.split()[0]}; yt-dlp needs 3.10 or newer")
else:
    line("OK", "Python", sys.version.split()[0])

try:
    import yt_dlp
    line("OK", "yt-dlp", yt_dlp.version.__version__)
    try:
        import yt_dlp_ejs  # noqa: F401
        line("OK", "yt-dlp-ejs", "installed")
    except ImportError:
        ok = False
        line("MISSING", "yt-dlp-ejs", 'reinstall with: pip install -U "yt-dlp[default]"')
except ImportError:
    if shutil.which("yt-dlp"):
        line("OK", "yt-dlp", f"{shutil.which('yt-dlp')} (outside this Python; make sure it has yt-dlp-ejs)")
    else:
        ok = False
        line("MISSING", "yt-dlp", 'pip install "yt-dlp[default]"')

# Minimum versions yt-dlp accepts (yt_dlp/utils/_jsruntime.py, 2026.11.23)
MIN_JS = {"deno": (2, 3, 0), "node": (22, 0, 0), "bun": (1, 2, 11)}
found = []
for rt, minimum in MIN_JS.items():
    if shutil.which(rt):
        out = subprocess.run([rt, "--version"], capture_output=True, text=True).stdout
        m = re.search(r"(\d+)\.(\d+)\.(\d+)", out)
        ver = tuple(int(x) for x in m.groups()) if m else (0, 0, 0)
        found.append((rt, ver, ver >= minimum))
good = [f for f in found if f[2]]
if good:
    rt, ver, _ = good[0]
    line("OK", "JS runtime", f"{rt} {'.'.join(map(str, ver))}")
else:
    ok = False
    seen = ", ".join(f"{rt} {'.'.join(map(str, v))}" for rt, v, _ in found) or "none"
    line("MISSING", "JS runtime", f"found: {seen}; YouTube needs Node.js 22+, Deno 2.3+ or Bun 1.2.11+ (https://nodejs.org)")

for name in ("ffmpeg", "ffprobe"):
    if shutil.which(name):
        line("OK", name, shutil.which(name))
    else:
        ok = False
        line("MISSING", name, "macOS: brew install ffmpeg | Debian/Ubuntu: sudo apt install ffmpeg")

try:
    import PIL
    line("OK", "Pillow", PIL.__version__)
except ImportError:
    ok = False
    line("MISSING", "Pillow", "pip install pillow")

try:
    import faster_whisper
    line("OK", "faster-whisper", f"{faster_whisper.__version__} (optional)")
except ImportError:
    line("OPTION", "faster-whisper", "only for videos without subtitles: pip install faster-whisper")

print("READY" if ok else "NOT READY")
sys.exit(0 if ok else 1)
