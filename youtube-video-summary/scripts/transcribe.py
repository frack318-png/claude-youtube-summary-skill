#!/usr/bin/env python3
"""Transcribe a video or audio file locally with faster-whisper.

Usage: python transcribe.py <audio-or-video> <out_prefix> [--model medium] [--language zh]

Writes <out_prefix>.json (segments with start/end) and <out_prefix>.txt
([m:ss] lines). Audio is decoded with ffmpeg to 16 kHz mono float32 first,
which avoids PyAV version issues inside faster-whisper.

The first run downloads the model from Hugging Face (medium is about 1.5 GB).
"""
import argparse
import json
import subprocess
import sys

from common import fmt, tool

PROMPTS = {
    # Without a prompt, Whisper often writes Mandarin in Traditional characters.
    "zh": "以下是普通话的内容，使用简体中文。",
}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("src")
    ap.add_argument("out_prefix")
    ap.add_argument("--model", default="medium", help="tiny, base, small, medium, large-v3 ...")
    ap.add_argument("--language", default=None, help="e.g. en, zh, ja; omit to auto-detect")
    a = ap.parse_args()

    try:
        import numpy as np
        from faster_whisper import WhisperModel
    except ImportError:
        sys.exit("MISSING faster-whisper: install it with `pip install faster-whisper` (see README).")

    raw = subprocess.run(
        [tool("ffmpeg"), "-nostdin", "-v", "error", "-i", a.src, "-ac", "1", "-ar", "16000", "-f", "f32le", "-"],
        capture_output=True, check=True, stdin=subprocess.DEVNULL,
    ).stdout
    audio = np.frombuffer(raw, np.float32)
    model = WhisperModel(a.model, device="cpu", compute_type="int8")
    segs, info = model.transcribe(audio, language=a.language, vad_filter=True,
                                  initial_prompt=PROMPTS.get(a.language or ""))
    rows = [{"start": round(s.start, 1), "end": round(s.end, 1), "text": s.text.strip()} for s in segs]
    with open(a.out_prefix + ".json", "w", encoding="utf-8") as f:
        json.dump({"model": a.model, "language": info.language, "segments": rows}, f, ensure_ascii=False, indent=1)
    with open(a.out_prefix + ".txt", "w", encoding="utf-8") as f:
        for r in rows:
            f.write(f"[{fmt(r['start'])}] {r['text']}\n")
    print(f"MODEL {a.model} LANGUAGE {info.language} SEGMENTS {len(rows)} -> {a.out_prefix}.txt")


if __name__ == "__main__":
    main()
