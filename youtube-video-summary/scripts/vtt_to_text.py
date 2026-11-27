#!/usr/bin/env python3
"""Turn a yt-dlp .vtt subtitle file into timestamped plain text.

YouTube auto captions repeat the previous line in every cue, which makes the
raw text three to four times longer. This script strips tags and the rolling
repeats, then merges lines into paragraphs of a fixed length.

Usage: python vtt_to_text.py <subs.vtt> <out.txt> [--chunk 30]
"""
import argparse
import html
import re

from common import fmt

TS = re.compile(r"(\d+):(\d{2}):(\d{2})\.(\d{3})\s+-->")
TAG = re.compile(r"<[^>]+>")


def parse(path):
    cues, start, lines = [], None, []
    for raw in open(path, encoding="utf-8"):
        line = raw.rstrip("\n")
        m = TS.match(line)
        if m:
            if start is not None and lines:
                cues.append((start, lines))
            h, mi, s, ms = map(int, m.groups())
            start, lines = h * 3600 + mi * 60 + s + ms / 1000, []
        elif start is not None and line.strip() and not line.startswith(("WEBVTT", "Kind:", "Language:")):
            text = html.unescape(TAG.sub("", line)).strip()
            if text:
                lines.append(text)
    if start is not None and lines:
        cues.append((start, lines))
    return cues


def dedupe(cues):
    out, last = [], ""
    for start, lines in cues:
        for text in lines:
            if text == last or (out and text == out[-1][1]):
                continue
            out.append((start, text))
            last = text
    return out


def is_cjk(rows):
    return any("぀" <= ch <= "鿿" or "가" <= ch <= "힯" for _, t in rows[:50] for ch in t)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("vtt")
    ap.add_argument("out")
    ap.add_argument("--chunk", type=int, default=30, help="seconds per paragraph")
    a = ap.parse_args()
    rows = dedupe(parse(a.vtt))
    paras, cur_start, cur = [], None, []
    for start, text in rows:
        if cur_start is None:
            cur_start = start
        if start - cur_start >= a.chunk and cur:
            paras.append((cur_start, cur))
            cur_start, cur = start, []
        cur.append(text)
    if cur:
        paras.append((cur_start, cur))
    sep = "" if is_cjk(rows) else " "
    with open(a.out, "w", encoding="utf-8") as f:
        for start, texts in paras:
            f.write(f"[{fmt(start)}] {sep.join(texts)}\n")
    print(f"CUES {len(rows)} PARAGRAPHS {len(paras)} -> {a.out}")


if __name__ == "__main__":
    main()
