#!/usr/bin/env python3
"""Capture a frame at every scene change, fill long static stretches, and build contact sheets.

Usage:
  python scene_frames.py <video.mp4> <outdir> [--threshold 0.25] [--max-gap 90] [--gap-step 20] [--dedupe]

Output:
  <outdir>/frames/f_<seconds>_<idx>.jpg   full-size frames
  <outdir>/frames_index.tsv              idx, seconds, time, source (start/scene/gap), file
  <outdir>/sheets/sheet_NN.jpg           12 frames per sheet, labelled "#idx m:ss"
                                         (yellow = scene change, cyan = gap fill)
"""
import argparse
import glob
import os
import re

from common import fmt, run, tool

FONT_CANDIDATES = [
    "/System/Library/Fonts/Supplemental/Arial Bold.ttf",       # macOS
    "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",     # Debian/Ubuntu
    "C:\\Windows\\Fonts\\arialbd.ttf",                          # Windows
]


def duration(video):
    r = run([tool("ffprobe"), "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", video])
    return float(r.stdout.strip())


def grab(video, t, path):
    run([tool("ffmpeg"), "-nostdin", "-v", "error", "-y", "-ss", f"{t:.2f}", "-i", video,
         "-frames:v", "1", "-q:v", "3", path])


def dhash(path, n=16):
    from PIL import Image
    im = Image.open(path).convert("L").resize((n + 1, n))
    px = list(im.tobytes())
    return [px[r * (n + 1) + c] > px[r * (n + 1) + c + 1] for r in range(n) for c in range(n)]


def dedupe_recurring(rows, thr=56, window=6):
    """Drop repeats of a shot that keeps coming back (usually a host talking to camera).

    A frame counts as recurring when 3 or more frames in the video look like it.
    A recurring frame is dropped if it looks like one of the last 6 kept frames.
    Known limit: terminal or document screens that differ only in text look
    alike to the hash and get dropped too, so use this only on long videos.
    """
    hs = [dhash(r[3]) for r in rows]
    n = len(hs)

    def dist(i, j):
        return sum(x != y for x, y in zip(hs[i], hs[j]))

    recurring = [sum(1 for j in range(n) if j != i and dist(i, j) <= thr) >= 3 for i in range(n)]
    kept = []
    for i in range(n):
        if recurring[i] and any(dist(i, j) <= thr for j in kept[-window:]):
            continue
        kept.append(i)
    return [rows[i] for i in kept], n - len(kept)


def load_font(size):
    from PIL import ImageFont
    for p in FONT_CANDIDATES:
        if os.path.exists(p):
            return ImageFont.truetype(p, size)
    return ImageFont.load_default()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("video")
    ap.add_argument("outdir")
    ap.add_argument("--threshold", type=float, default=0.25, help="ffmpeg scene score (0-1)")
    ap.add_argument("--max-gap", type=float, default=90, help="fill gaps longer than this many seconds")
    ap.add_argument("--gap-step", type=float, default=20, help="seconds between fill frames")
    ap.add_argument("--dedupe", action="store_true",
                    help="drop recurring host shots; may also drop text-only screen changes")
    a = ap.parse_args()

    try:
        from PIL import Image, ImageDraw
    except ImportError:
        raise SystemExit("MISSING Pillow: install it with `pip install pillow` (see README).")

    frames_dir = os.path.join(a.outdir, "frames")
    sheets_dir = os.path.join(a.outdir, "sheets")
    os.makedirs(frames_dir, exist_ok=True)
    os.makedirs(sheets_dir, exist_ok=True)
    total = duration(a.video)

    # 1. Scene detection: collect timestamps only; frames are grabbed separately
    r = run([tool("ffmpeg"), "-nostdin", "-hide_banner", "-i", a.video, "-vf",
             f"select='gt(scene,{a.threshold})',showinfo", "-an", "-f", "null", "-"])
    scene_times = [float(x) for x in re.findall(r"pts_time:([0-9.]+)", r.stderr)]
    points = [(1.0, "start")] + [(t, "scene") for t in scene_times]

    # 2. Gap fill: slow fades and static screens never trigger a scene change
    filled = []
    edges = [p[0] for p in points] + [total]
    for i, (t, src) in enumerate(points):
        filled.append((t, src))
        nxt = edges[i + 1]
        if nxt - t > a.max_gap:
            g = t + a.gap_step
            while g < nxt - a.gap_step / 2:
                filled.append((g, "gap"))
                g += a.gap_step

    rows = []
    for idx, (t, src) in enumerate(filled, 1):
        path = os.path.join(frames_dir, f"f_{int(t):05d}_{idx:03d}.jpg")
        grab(a.video, t + 0.3 if src == "scene" else t, path)
        if os.path.exists(path):
            rows.append((idx, t, src, path))
    if not rows:
        raise SystemExit("NO_FRAMES: ffmpeg could not read the video.")

    dropped = 0
    if a.dedupe:
        rows, dropped = dedupe_recurring(rows)

    with open(os.path.join(a.outdir, "frames_index.tsv"), "w", encoding="utf-8") as f:
        f.write("idx\tseconds\ttime\tsource\tfile\n")
        for idx, t, src, path in rows:
            f.write(f"{idx}\t{t:.1f}\t{fmt(t)}\t{src}\t{os.path.basename(path)}\n")

    # 3. Contact sheets: landscape 3x4, portrait 4x3
    first = Image.open(rows[0][3])
    portrait = first.height > first.width
    tw, th, cols = (270, 480, 4) if portrait else (480, 270, 3)
    per = 12
    font = load_font(26)
    for s in range(0, len(rows), per):
        chunk = rows[s:s + per]
        nrows = (len(chunk) + cols - 1) // cols
        sheet = Image.new("RGB", (tw * cols, th * nrows), "black")
        for k, (idx, t, src, path) in enumerate(chunk):
            im = Image.open(path).convert("RGB")
            im.thumbnail((tw, th))
            cell = Image.new("RGB", (tw, th), "black")
            cell.paste(im, ((tw - im.width) // 2, (th - im.height) // 2))
            d = ImageDraw.Draw(cell)
            label = f"#{idx} {fmt(t)}"
            d.rectangle([0, 0, 16 * len(label) + 8, 34], fill="cyan" if src == "gap" else "yellow")
            d.text((5, 2), label, fill="black", font=font)
            sheet.paste(cell, ((k % cols) * tw, (k // cols) * th))
        sheet.save(os.path.join(sheets_dir, f"sheet_{s // per + 1:02d}.jpg"), quality=85)

    n_gap = sum(1 for r_ in rows if r_[2] == "gap")
    print(f"DURATION {fmt(total)} FRAMES {len(rows)} (scene {len(rows) - n_gap}, gap {n_gap}, deduped {dropped}) "
          f"SHEETS {len(glob.glob(os.path.join(sheets_dir, '*.jpg')))} -> {a.outdir}")


if __name__ == "__main__":
    main()
