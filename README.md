```markdown
# AI PPT Explainer

[![Python](https://img.shields.io/badge/Python-3.10+-blue.svg)](https://www.python.org/)
[![License](https://img.shields.io/badge/License-MIT-green.svg)](LICENSE)
[![Platform](https://img.shields.io/badge/Platform-Windows-lightgrey.svg)]()

[中文文档](https://github.com/1458753010-bit/ai-ppt-explainer/blob/main/README_CN.md) | English

An automated Python tool that converts PowerPoint presentations into AI-narrated MP4 videos with subtitles.

## ✨ Features

- **Batch Processing**: Automatically process multiple PPT files in the input directory
- **AI Script Generation**: Uses DeepSeek API to generate natural, conversational narration for each slide
- **Smart Caching**: Reuses generated scripts (JSON) and audio files to save time and API costs
- **Text-to-Speech**: Prioritizes ByteDance (Doubao) TTS, auto-fallback to Edge TTS
- **Auto Subtitles**: Generates SRT subtitles with precise timing and burns them into the video
- **Video Effects**: Auto-scaling, letterboxing, and fade transitions

## 🎬 Demo

### Input PPT
![Input PPT](https://raw.githubusercontent.com/1458753010-bit/ai-ppt-explainer/main/assets/demo-output.png)

### Generated Video with Subtitles
![Video Demo](https://raw.githubusercontent.com/1458753010-bit/ai-ppt-explainer/main/assets/demo-video.png.png)

### Output Files
![Output Files](https://raw.githubusercontent.com/1458753010-bit/ai-ppt-explainer/main/assets/demo-output-Detailed-document.png)

---

## 🚀 Quick Start

### Requirements

- Windows 10/11
- Microsoft PowerPoint (Desktop version, must be launchable)
- Python 3.10+
- FFmpeg (command `ffmpeg` available in PATH, or specify via environment variable)

> Note: This project uses `pywin32 + PowerPoint COM` for slide export, not compatible with WPS.

### Install Dependencies

```bash
pip install -r ppt2video/requirements.txt
```

Use mirror for faster download (China):

```bash
pip install -r ppt2video/requirements.txt -i https://pypi.tuna.tsinghua.edu.cn/simple
```

Configure API Keys (Environment Variables)

The project reads API keys from environment variables for security.

Required (for script generation):
- `DEEPSEEK_API_KEY`

Doubao TTS (recommended, two options):

Option	Variables	
A	`DOUBAO_AK` + `DOUBAO_SK` + `DOUBAO_APP_ID`	
B	`DOUBAO_ACCESS_TOKEN`	

Optional:
- `FFMPEG_PATH`: Absolute path to ffmpeg.exe (if not in PATH)

Windows PowerShell Example:

```powershell
# DeepSeek (Required)
$env:DEEPSEEK_API_KEY = "sk-xxxx"

# Doubao (Recommended)
$env:DOUBAO_AK = "your_ak"
$env:DOUBAO_SK = "your_sk"
$env:DOUBAO_APP_ID = "your_app_id"

# Or use token
# $env:DOUBAO_ACCESS_TOKEN = "your_token"

# Optional: specify ffmpeg path
# $env:FFMPEG_PATH = "C:\\ffmpeg\\bin\\ffmpeg.exe"
```

If Doubao is not configured, the program auto-fallbacks to Edge TTS (free).

---

🛠️ Usage

1. Place your `.ppt` or `.pptx` files in `ppt2video/input_ppts/`
2. Run from project root:

```bash
python -m ppt2video.main
```

3. Check outputs:
- Final videos: `ppt2video/output/video/`
- Scripts (JSON): `ppt2video/output/scripts/`
- Audio files: `ppt2video/output/audio/`
- Subtitles (SRT): `ppt2video/output/subtitles/`

---

❓ FAQ

Q: FFmpeg not found?
- Run `ffmpeg -version` to verify it's in PATH
- Or set `FFMPEG_PATH` environment variable

Q: PowerPoint export fails?
- Ensure Microsoft PowerPoint Desktop is installed
- Ensure PPT is not encrypted or corrupted
- Launch PowerPoint manually once to dismiss any dialogs

Q: How to reuse/edit generated scripts?
- The program reads `output/scripts/<ppt_name>.json` if exists
- Edit the `script` field in JSON and re-run

---

📂 Project Structure

```
ppt2video/
├── config.py              # Configuration (env vars, video params)
├── main.py                # Entry point
├── requirements.txt       # Python dependencies
├── input_ppts/            # Input PPT directory
├── output/                # Output directory
│   ├── images/            # Exported slide images
│   ├── scripts/           # Generated scripts (JSON)
│   ├── audio/             # Audio files
│   ├── subtitles/         # SRT subtitles
│   └── video/             # Final MP4 videos
└── core/
    ├── ppt_parser.py      # Parse PPT + export images via PowerPoint
    ├── script_gen.py      # DeepSeek API for script generation
    ├── tts_engine.py      # Doubao/Edge TTS synthesis
    ├── subtitle_gen.py    # Auto subtitle timing & generation
    └── video_builder.py   # FFmpeg video composition
```

---

🌟 Star History

[![Star History Chart](https://api.star-history.com/svg?repos=1458753010-bit/ai-ppt-explainer&type=Date)](https://star-history.com/#1458753010-bit/ai-ppt-explainer&Date)

---

📜 License

This project is open-sourced under the [MIT](LICENSE) License.
