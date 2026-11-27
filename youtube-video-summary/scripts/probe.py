#!/usr/bin/env python3
"""Read a video's metadata and subtitle status without downloading it.

Usage: python probe.py "<YouTube URL>" [--cookies-from-browser <browser>]

Prints title, channel, duration, upload date, original language, the manual
subtitle languages, and the original-language auto-caption code (yt-dlp marks
it with an `-orig` suffix, e.g. `en-orig`). The hundreds of machine-translated
auto-caption languages are not listed.
"""
import argparse
import json
import sys

from common import run, ytdlp_cmd


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("url")
    ap.add_argument("--cookies-from-browser", dest="cookies", help="only with the user's consent")
    a = ap.parse_args()
    cookies = ["--cookies-from-browser", a.cookies] if a.cookies else []
    r = run(ytdlp_cmd() + cookies + ["--skip-download", "-J", a.url])
    if r.returncode != 0:
        print("PROBE_FAILED")
        errors = [line for line in r.stderr.splitlines() if "ERROR" in line]
        print("\n".join(errors) or r.stderr[-800:])
        sys.exit(1)
    d = json.loads(r.stdout)
    manual = [k for k in sorted((d.get("subtitles") or {}).keys()) if k != "live_chat"]
    auto_orig = [k for k in (d.get("automatic_captions") or {}) if k.endswith("-orig")]
    up = d.get("upload_date") or ""
    print(f"Title: {d.get('title')}")
    print(f"Channel: {d.get('channel') or d.get('uploader')}")
    print(f"Duration: {d.get('duration_string')} ({d.get('duration')} s)")
    print(f"Upload date: {up[:4]}-{up[4:6]}-{up[6:]}" if up else "Upload date: unknown")
    print(f"Language: {d.get('language') or 'not set'}")
    print(f"Manual subtitles: {', '.join(manual) if manual else 'none'}")
    print(f"Original-language auto captions: {', '.join(auto_orig) if auto_orig else 'none'}")
    print(f"Live status: {d.get('live_status')}")
    print(f"Availability: {d.get('availability')}")


if __name__ == "__main__":
    main()
