#!/usr/bin/env python3
"""Download subtitles, audio or a 720p video with yt-dlp.

Usage:
  python fetch.py subs  "<URL>" <workdir> --lang en          # manual subtitles
  python fetch.py auto  "<URL>" <workdir> --lang en-orig     # original-language auto captions
  python fetch.py audio "<URL>" <workdir>                    # audio only, for transcription
  python fetch.py video "<URL>" <workdir> [--section 3:00-5:00]

Files land in <workdir> as subs.<lang>.vtt, audio.<ext> or video.mp4.
Add --cookies-from-browser <browser> only after the user agrees (see SKILL.md).
"""
import argparse
import glob
import os
import sys
import urllib.request

from common import run, ytdlp_cmd


def system_proxy():
    """The proxy the OS or environment is set to use, if any.

    yt-dlp itself picks this up, but --download-sections hands the download to
    ffmpeg, which does not read the macOS/Windows system proxy. Behind a proxy
    ffmpeg then times out ("ffmpeg exited with code 196"), so we pass it on.
    """
    p = urllib.request.getproxies()
    return p.get("https") or p.get("http")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("kind", choices=["subs", "auto", "audio", "video"])
    ap.add_argument("url")
    ap.add_argument("workdir")
    ap.add_argument("--lang", help="subtitle language code from probe.py")
    ap.add_argument("--section", help="video only: download just this range, e.g. 3:00-5:00")
    ap.add_argument("--cookies-from-browser", dest="cookies", help="only with the user's consent")
    a = ap.parse_args()
    os.makedirs(a.workdir, exist_ok=True)

    cmd = ytdlp_cmd()
    if a.cookies:
        cmd += ["--cookies-from-browser", a.cookies]
    if a.kind in ("subs", "auto"):
        if not a.lang:
            sys.exit("--lang is required for subtitles")
        flag = "--write-subs" if a.kind == "subs" else "--write-auto-subs"
        cmd += ["--skip-download", flag, "--sub-langs", a.lang, "--sub-format", "vtt",
                "-o", os.path.join(a.workdir, "subs")]
    elif a.kind == "audio":
        cmd += ["-f", "ba[ext=m4a]/ba", "-o", os.path.join(a.workdir, "audio.%(ext)s")]
    else:
        # Prefer H.264: YouTube often serves AV1 in mp4, which older ffmpeg builds cannot decode.
        cmd += ["-f", "bv*[height<=720][vcodec^=avc1]+ba[ext=m4a]/bv*[height<=720][ext=mp4]+ba[ext=m4a]/b[height<=720]",
                "--merge-output-format", "mp4", "-o", os.path.join(a.workdir, "video.%(ext)s")]
        if a.section:
            cmd += ["--download-sections", f"*{a.section.lstrip('*')}"]
            proxy = system_proxy()
            if proxy:
                cmd += ["--proxy", proxy]
    r = run(cmd + [a.url])
    if r.returncode != 0:
        print("FETCH_FAILED")
        errors = [line for line in r.stderr.splitlines() if "ERROR" in line]
        print("\n".join(errors) or r.stderr[-800:])
        sys.exit(1)
    pattern = {"subs": "subs.*.vtt", "auto": "subs.*.vtt", "audio": "audio.*", "video": "video.mp4"}[a.kind]
    files = sorted(glob.glob(os.path.join(a.workdir, pattern)))
    if not files:
        print("FETCH_EMPTY: yt-dlp finished but produced no file; check the language code.")
        sys.exit(1)
    for f in files:
        print(f"SAVED {f}")


if __name__ == "__main__":
    main()
