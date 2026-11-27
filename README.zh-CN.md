# claude-youtube-summary-skill

**让 Claude Code 帮你看 YouTube。**贴上链接后，Claude 会读字幕（没有字幕就在你的电脑上转写），需要时看画面，最后回给你带时间戳的重点。画面和口播对不上的地方，也会另外列出来。

[English](README.md)

Claude Code 本身打不开 YouTube 链接。这个 skill 给它三样工具：用 [yt-dlp](https://github.com/yt-dlp/yt-dlp) 抓字幕和影片，用 [FFmpeg](https://ffmpeg.org) 截图，没有字幕的影片用 [faster-whisper](https://github.com/SYSTRAN/faster-whisper) 转写。

## 三个特点

- **免费，不用 API key。**全部用开源工具在你的电脑上跑，只花读文字和截图的 Claude token。
- **没字幕也能用。**影片没有字幕时，用 Whisper 在本机转写。
- **也看画面。**每次换画面就截一张，拼成总览图，图表、程序代码和操作画面都会写进总结；最后列出画面和口播不一致的地方。

每支影片开始前，Claude 会先问你两题：要不要看画面、总结要多详细。

## 实际效果

一支 52 秒影片的真实结果（[完整样张](docs/sample-summary.md)，英文）：

> **画面与口播不一致**
> - `[00:05]–[00:09]` 口播举的例子是火鸡和奶奶到达，但画面上输入的句子是 Q4 预算检查、订平安夜晚餐和交客户报告，拆出来的 3 个任务里没有火鸡和奶奶。

那支影片 Claude 读的总览图（11 张，每个画面一张）：

![标有时间的 11 格总览图](docs/images/contact-sheet-example.jpg)

我们自己实测的成本（一张总览图约 2,000 token）：

| 影片 | 截图 | 读画面的 token |
|---|---|---|
| 52 秒产品影片 | 11 张，1 张总览图 | 约 2,000，另读 3 张原图 |
| 14 分钟财经节目（口播加图表） | 47 张，4 张总览图 | 约 1.2 万 |
| 10 分钟教学（口播加录屏） | 105 张，9 张总览图 | 约 2.2 万 |

在 Apple M5 Pro 的 MacBook 上，用 Whisper `medium` 转写那支 52 秒影片花了 17 秒。

## 安装

**最简单：让 Claude 帮你装。**在 Claude Code 贴上：

```text
帮我安装 https://github.com/frack318-png/claude-youtube-summary-skill 的 youtube-video-summary skill，照它的 README 做，要装系统级的东西之前先问我。
```

**或自己动手装：**

需要 Python 3.10 以上、FFmpeg，以及一种 JavaScript 运行环境：Node.js 22+、Deno 2.3+ 或 Bun 1.2.11+。yt-dlp 要靠它通过 YouTube 播放器的验证。

**1. 把 skill 复制进 Claude Code**

```bash
git clone https://github.com/frack318-png/claude-youtube-summary-skill.git
mkdir -p ~/.claude/skills
cp -R claude-youtube-summary-skill/youtube-video-summary ~/.claude/skills/
```

**2. 安装 FFmpeg 和 Node.js**（先用 `ffmpeg -version`、`node -v` 看有没有）：

```bash
brew install ffmpeg node          # macOS（Homebrew）
sudo apt install ffmpeg           # Debian / Ubuntu；Node.js 22+ 到 https://nodejs.org 下载
```

**3. 为 skill 建 Python 环境**，位置是 `~/.venvs/yt-summary`（skill 默认找这里）。用 [uv](https://docs.astral.sh/uv/)：

```bash
uv venv --python 3.12 ~/.venvs/yt-summary
uv pip install --python ~/.venvs/yt-summary/bin/python "yt-dlp[default]" pillow faster-whisper
```

或用 pip（你的 `python3` 要 3.10 以上；Apple 命令行工具自带的可能是 3.9）：

```bash
python3 -m venv ~/.venvs/yt-summary
~/.venvs/yt-summary/bin/pip install "yt-dlp[default]" pillow faster-whisper
```

- `faster-whisper` 可以不装，只看有字幕的影片就够了。第一次转写会下载模型，`medium` 约 1.5 GB。
- 要装 `yt-dlp[default]`，不是 `yt-dlp`：里面的 `yt-dlp-ejs` 负责通过 YouTube 播放器的验证。
- 想用别的 Python，在环境变量设 `YT_SUMMARY_PYTHON=/path/to/python`。

**4. 检查安装**

```bash
~/.venvs/yt-summary/bin/python ~/.claude/skills/youtube-video-summary/scripts/check_deps.py
```

最后一行显示 `READY` 就好了。重开 Claude Code，让它读到新的 skill。

## 使用

在 Claude Code 贴上链接：

```text
总结这个影片：https://www.youtube.com/watch?v=...
```

Claude 会先查字幕状况、问你两题，再把总结回在对话里。下载的档案放在暂存资料夹，用完就删；要保留逐字稿或截图时跟它说。

## 限制

- 会员专属、年龄限制和私人影片要用浏览器的 YouTube 登录。Claude 用 `--cookies-from-browser` 前会先问你，cookies 不会存成档案。
- 付费电影和租借影片有 DRM 加密，下载不了。
- YouTube 要求“confirm you're not a bot”时，换个网络或 VPN 节点通常就好。
- 自动字幕和 Whisper 会把人名、数字转错。有看画面时以画面上的字为准；没看画面时，Claude 会注明改了哪些。
- 为 Claude Code 写的。其他会读 `SKILL.md` 的 agent 也许能用，但我们没测过。

## 免责声明

这个 skill 只用来总结你自己要看的影片。请遵守 YouTube 服务条款、尊重创作者的版权：下载的影片不要保留、转发或重新上传。本项目与 YouTube、Google、Anthropic 无关。

## 授权

[MIT](LICENSE)。由 [ToDoForce](https://todoforce.web.app) 团队制作。
