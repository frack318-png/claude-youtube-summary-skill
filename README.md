# claude-youtube-summary-skill

**Let Claude Code watch YouTube for you.** Paste a link, and Claude reads the subtitles (or transcribes the audio on your machine), looks at the screen when it matters, and replies with a timestamped summary, plus a list of places where what is shown and what is said do not match.

[简体中文说明](README.zh-CN.md)

Claude Code cannot open a YouTube link by itself. This skill gives it the tools: [yt-dlp](https://github.com/yt-dlp/yt-dlp) to fetch subtitles and video, [FFmpeg](https://ffmpeg.org) to capture screenshots, and [faster-whisper](https://github.com/SYSTRAN/faster-whisper) for videos without subtitles.

## Why use it

- **Free, no API key.** Everything runs on your computer with open-source tools. The only cost is the Claude tokens for reading the text and screenshots.
- **Works without subtitles.** If a video has no subtitles, it transcribes the audio locally with Whisper.
- **Reads the screen, too.** It captures a frame at every scene change and builds contact sheets, so charts, code and UI make it into the summary. Then it lists where the visuals and the narration disagree.

Before each video, Claude asks two quick questions: whether to look at the screen, and how detailed the summary should be.

## What you get

A real run on a 52-second video ([full sample output](docs/sample-summary.md)):

> **Visuals vs narration**
> - `[00:05]–[00:09]` The narration's example is the turkey and grandma's arrival, but the sentence typed on screen is about the Q4 budget review, a Christmas Eve dinner table and the client report; the turkey and grandma do not appear among the 3 tasks found.

The contact sheet Claude read for that video (11 frames, one per scene):

![Contact sheet with 11 frames labelled by time](docs/images/contact-sheet-example.jpg)

Measured on our own runs (one contact sheet is about 2,000 tokens):

| Video | Screenshots | Tokens to read the screen |
|---|---|---|
| 52-second product video | 11 frames, 1 sheet | about 2,000 + 3 full frames |
| 14-minute talk show with charts | 47 frames, 4 sheets | about 12,000 |
| 10-minute tutorial with screen recording | 105 frames, 9 sheets | about 22,000 |

Transcribing the 52-second video with Whisper `medium` took 17 seconds on an Apple M5 Pro MacBook.

## Install

**Easiest: let Claude do it.** Paste this into Claude Code:

```text
Install the youtube-video-summary skill from https://github.com/frack318-png/claude-youtube-summary-skill — follow its README, and ask me before installing anything system-wide.
```

**Or install it yourself:**

You need Python 3.10 or newer, FFmpeg, and a JavaScript runtime: Node.js 22+, Deno 2.3+ or Bun 1.2.11+. yt-dlp needs one to solve YouTube's player challenges.

**1. Copy the skill into Claude Code**

```bash
git clone https://github.com/frack318-png/claude-youtube-summary-skill.git
mkdir -p ~/.claude/skills
cp -R claude-youtube-summary-skill/youtube-video-summary ~/.claude/skills/
```

**2. Install FFmpeg and Node.js** if you do not have them (`ffmpeg -version`, `node -v`):

```bash
brew install ffmpeg node          # macOS with Homebrew
sudo apt install ffmpeg           # Debian / Ubuntu; get Node.js 22+ from https://nodejs.org
```

**3. Create a Python environment for the skill** at `~/.venvs/yt-summary` (the skill looks there by default). With [uv](https://docs.astral.sh/uv/):

```bash
uv venv --python 3.12 ~/.venvs/yt-summary
uv pip install --python ~/.venvs/yt-summary/bin/python "yt-dlp[default]" pillow faster-whisper
```

Or with plain pip (your `python3` must be 3.10+; the one that comes with Apple's command line tools may be 3.9):

```bash
python3 -m venv ~/.venvs/yt-summary
~/.venvs/yt-summary/bin/pip install "yt-dlp[default]" pillow faster-whisper
```

- `faster-whisper` is optional; leave it out if you only need videos that have subtitles. The first transcription downloads the model (about 1.5 GB for `medium`).
- Install `yt-dlp[default]`, not plain `yt-dlp`: the extra package `yt-dlp-ejs` is what solves YouTube's player challenges.
- To use another Python, set `YT_SUMMARY_PYTHON=/path/to/python` in your environment.

**4. Check the setup**

```bash
~/.venvs/yt-summary/bin/python ~/.claude/skills/youtube-video-summary/scripts/check_deps.py
```

It should end with `READY`. Restart Claude Code so it picks up the new skill.

## Use

In Claude Code, paste a link and ask:

```text
Summarize this video: https://www.youtube.com/watch?v=...
```

Claude checks the video's subtitles, asks the two questions, and replies in the conversation. Downloaded files go to a temporary folder and are deleted afterwards unless you ask to keep the transcript or screenshots.

## Limits

- Members-only, age-restricted and private videos need your browser's YouTube login. Claude will ask before using `--cookies-from-browser`, and cookies are never saved to a file.
- Paid movies and rentals are DRM-protected and cannot be downloaded.
- If YouTube asks you to "confirm you're not a bot", switching network or VPN usually helps.
- Auto captions and Whisper get names and numbers wrong. When screenshots are read, on-screen text wins; otherwise Claude flags what it corrected.
- Written for Claude Code. Other agents that read `SKILL.md` files may work, but we have not tested them.

## Files

```text
youtube-video-summary/
  SKILL.md               the instructions Claude follows
  scripts/check_deps.py  checks what is installed and how to fix what is missing
  scripts/probe.py       title, duration and subtitle status, without downloading
  scripts/fetch.py       downloads subtitles, audio or a 720p video with yt-dlp
  scripts/vtt_to_text.py turns subtitles into timestamped paragraphs
  scripts/transcribe.py  local transcription with faster-whisper
  scripts/scene_frames.py screenshots at scene changes, plus contact sheets
```

## Disclaimer

This skill is for summarizing videos for your own use. Follow YouTube's Terms of Service and respect creators' copyright: do not keep, share or re-upload downloaded videos. Not affiliated with YouTube, Google or Anthropic.

## License

[MIT](LICENSE). Made by the team behind [ToDoForce](https://todoforce.web.app).
