"""Shared helpers: locate yt-dlp, ffmpeg and a JavaScript runtime.

All scripts in this folder are meant to run with the same Python that has
yt-dlp installed (see the README). yt-dlp is called as `python -m yt_dlp`
when it is importable, so PATH problems do not matter.
"""

import shutil
import subprocess
import sys


def ytdlp_cmd():
    """Return the command prefix for yt-dlp, including the JS runtime flag."""
    try:
        import yt_dlp  # noqa: F401
        base = [sys.executable, "-m", "yt_dlp"]
    except ImportError:
        exe = shutil.which("yt-dlp")
        if not exe:
            sys.exit("MISSING yt-dlp: install it with `pip install \"yt-dlp[default]\"` (see README).")
        base = [exe]
    # YouTube needs a JavaScript runtime to solve its player challenges.
    # yt-dlp uses Deno by default; Node or Bun must be enabled explicitly.
    # check_deps.py verifies the version.
    if shutil.which("deno"):
        return base
    for rt in ("node", "bun"):
        if shutil.which(rt):
            return base + ["--js-runtimes", rt]
    print("WARNING no JavaScript runtime (deno, node or bun) found; some videos may fail.", file=sys.stderr)
    return base


def tool(name):
    """Find ffmpeg or ffprobe."""
    exe = shutil.which(name)
    if not exe:
        sys.exit(f"MISSING {name}: install FFmpeg (macOS: `brew install ffmpeg`; Debian/Ubuntu: `sudo apt install ffmpeg`).")
    return exe


def run(cmd, **kw):
    return subprocess.run(cmd, capture_output=True, text=True, stdin=subprocess.DEVNULL, **kw)


def fmt(t):
    t = int(t)
    return f"{t // 3600}:{t % 3600 // 60:02d}:{t % 60:02d}" if t >= 3600 else f"{t // 60}:{t % 60:02d}"
