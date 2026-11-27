---
name: youtube-video-summary
description: "Summarize a YouTube video from its link: fetch subtitles with yt-dlp (or transcribe locally with faster-whisper when there are none), optionally capture scene-change screenshots and contact sheets to read what is on screen, then reply with a timestamped summary and a list of places where the visuals and the narration disagree. Use whenever the user pastes a YouTube, youtu.be or Shorts link and asks to summarize, explain, take notes on, or analyze the video. Trigger phrases: \"summarize this YouTube video\", \"what does this video say\", \"watch this video for me\", \"key points of this video\", \"look at the screen in this video\", \"总结这个影片\", \"这支 YouTube 讲什么\". Not for downloading videos to keep, editing videos, or re-uploading content."
---

# YouTube video summary

When the user shares a YouTube link, get the words (subtitles or a local transcript), look at the screen when it matters, and reply with a summary in the conversation.

## 0. Setup for every run

```bash
SK="<this skill's base directory>/scripts"
PY="${YT_SUMMARY_PYTHON:-$HOME/.venvs/yt-summary/bin/python}"; [ -x "$PY" ] || PY=python3
WORK="$(mktemp -d "${TMPDIR:-/tmp}/yt-summary-XXXXXX")"
"$PY" "$SK/check_deps.py"
```

- Run every script with `$PY`; it must be the Python that has yt-dlp, Pillow and (optionally) faster-whisper.
- If `check_deps.py` prints `NOT READY`, show the user the missing items and the install line it printed, then stop. Do not install anything without the user's go-ahead.
- Put every file for this run in `$WORK`.

## 1. Look up the video (no download)

```bash
"$PY" "$SK/probe.py" "<URL>"
```

It prints title, channel, duration, upload date, language, manual subtitle languages, and the original-language auto-caption code (ending in `-orig`, e.g. `en-orig`). Do not use `yt-dlp --list-subs` for this: it lists hundreds of machine-translated languages and hides which one is original.

## 2. Ask before starting (every time)

Ask both questions at once (use the AskUserQuestion tool when available). Put the video title, duration and subtitle status in the question so the user can decide.

1. **Look at the screen?**
   - Subtitles first, take screenshots only if needed (Recommended)
   - Take screenshots from the start
   - Subtitles only
2. **How detailed?**
   - Key points with timestamps (Recommended)
   - One short paragraph
   - Full section-by-section notes

Skip a question the user already answered. For videos over 30 minutes where screenshots are wanted, include the expected screenshot count and token cost (see section 4).

## 3. Get the words

Use the first source that exists, and say in the summary which one you used:

1. Manual subtitles in the video's original language.
2. Original-language auto captions (the `-orig` code from `probe.py`).
3. Local transcription, only when neither exists.

```bash
"$PY" "$SK/fetch.py" subs "<URL>" "$WORK" --lang <code>        # manual subtitles
"$PY" "$SK/fetch.py" auto "<URL>" "$WORK" --lang <code>-orig   # auto captions
"$PY" "$SK/vtt_to_text.py" "$WORK/subs.<code>.vtt" "$WORK/transcript.txt"

# No subtitles: audio only, then transcribe
"$PY" "$SK/fetch.py" audio "<URL>" "$WORK"
"$PY" "$SK/transcribe.py" "$WORK/audio.m4a" "$WORK/transcript" --model medium --language <en|zh|...>
```

- `vtt_to_text.py` removes the rolling repeats of auto captions and groups the text into 30-second paragraphs.
- Run transcription of videos over 10 minutes in the background and wait for it to finish. On a laptop CPU, `medium` takes roughly half the video's length. The first run downloads the model (about 1.5 GB). `small` is faster but makes more mistakes.
- Transcripts and auto captions get names, companies and numbers wrong (for example `claude.ai` written as `cloud.ai`). When you looked at the screen, trust on-screen text, URLs and file names for proper nouns. Otherwise fix obvious sound-alike errors from context and say so under "Sources and limits".

## 4. Look at the screen (when the user chose it, or the words need it)

Screenshots are needed when the narration says things like "as you can see", "click here", "this chart", or when the content depends on charts, code or UI. If the user chose "subtitles first", tell them why before taking screenshots.

```bash
"$PY" "$SK/fetch.py" video "<URL>" "$WORK"                     # 720p; add --section 3:00-5:00 for one part
"$PY" "$SK/scene_frames.py" "$WORK/video.mp4" "$WORK/frames"
```

- The script grabs a frame at every scene change and adds one every 20 seconds in stretches longer than 90 seconds without a change, so slow fades are not missed.
- Read the contact sheets in `$WORK/frames/sheets/` first (12 frames each; yellow label = scene change, cyan = gap fill). For small text, numbers or code, find the frame in `frames_index.tsv` and open the full-size image in `$WORK/frames/frames/`.
- Measured cost (one contact sheet is about 2,000 tokens, one full frame about 1,200):

| Video | Frames | Sheets | Sheets + 3 full frames |
|---|---|---|---|
| 14-min talk show with charts | 47 | 4 | about 12k tokens |
| 10-min multi-camera tutorial with screen recording | 105 | 9 | about 22k tokens |

- `--dedupe` drops repeated host shots (47 → 20 frames on the talk show), but it also drops screens that differ only in text, such as terminal output. Use it only for videos over 30 minutes when the user wants to save tokens, and mention it under "Sources and limits".

## 5. Reply with the summary (in the conversation, in the user's language)

1. **Video**: title, channel, upload date, duration, link.
2. **In one sentence**.
3. **Key points**: with timestamps, start each line with `[mm:ss]`; skip this for "one short paragraph"; follow the video's sections for full notes.
4. **On screen only** (if you looked): information shown but not said, such as chart numbers, requirements in small print, UI details.
5. **Visuals vs narration** (if you looked, always last before sources): each place where the screen and the narration disagree, with the timestamp, what was said and what was shown. State the difference only; do not decide which one is true. If none, write "No disagreements found."
6. **Sources and limits**: text source (manual subtitles, auto captions, or which Whisper model), how many screenshots you read, what you did not look at.

For investing, medical or legal videos, report what the video says without adding advice.

## 6. Clean up

- The video file was downloaded only to analyze it. Delete `$WORK` after replying, unless the user asks to keep the transcript or screenshots; then ask where to save them first.
- Never re-upload or redistribute the downloaded video.

## 7. Common problems

| Problem | What to do |
|---|---|
| `Sign in to confirm you're not a bot` | Ask the user to switch network or VPN node and retry. If it still fails, see the next row. |
| Members-only, age-restricted, or private video shared with the user | Needs `--cookies-from-browser <browser>` on `fetch.py`/`probe.py`. Explain which video and why login is needed, and run it only after the user agrees. On macOS a keychain prompt appears that the user must approve. Never save cookies to a file. |
| Paid movies, purchases and rentals | DRM-protected; cannot be downloaded. Tell the user. |
| `n challenge solving failed` or `No supported JavaScript runtime` | Make sure yt-dlp was installed as `yt-dlp[default]` and that Node, Deno or Bun is installed (`check_deps.py` shows both). |
| `--section` fails with `ffmpeg exited with code 196` / `Operation timed out` | Section downloads go through ffmpeg, which ignores the system proxy. `fetch.py` now passes the system proxy on automatically; if the network needs a proxy that is not set system-wide, download the whole video instead. |
| Premiere or live stream not started yet | The content does not exist yet; ask for the link again after it airs. |
