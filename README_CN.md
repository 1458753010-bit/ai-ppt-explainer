# PPT 转讲解视频工具 (AI PPT Explainer)

这是一个自动化 Python 工具，可将 `.ppt/.pptx` 批量转换为带 AI 讲解的 `MP4` 视频。

当前流程：
1. 读取 PPT 文本内容，并调用本地 Microsoft PowerPoint 导出每页图片。
2. 使用 DeepSeek 按页生成口语化讲解稿（若已存在脚本 JSON 会直接复用）。
3. 优先使用豆包 TTS 合成语音，失败时自动回退到 Edge TTS。
4. 使用 FFmpeg 合成分段视频并拼接为最终成片，支持字幕叠加。

---

## 功能特性

- 批量处理输入目录中的 PPT 文件
- 自动缓存并复用演讲稿（`output/scripts/*.json`）
- 自动缓存并复用已生成音频
- 支持每页 SRT 字幕自动生成与视频烧录
- 自动进行画面缩放、黑边填充、淡入淡出处理

---

## 运行环境

- Windows 10/11
- Microsoft PowerPoint（桌面版，必须可正常启动）
- Python 3.10+
- FFmpeg（可执行命令 `ffmpeg`，或通过环境变量指定路径）

> 说明：当前项目通过 `pywin32 + PowerPoint COM` 转图，不依赖 WPS。

---

## 安装依赖

在项目根目录执行：

```bash
pip install -r ppt2video/requirements.txt
```

如下载慢可使用镜像源：

```bash
pip install -r ppt2video/requirements.txt -i https://pypi.tuna.tsinghua.edu.cn/simple
```

---

## 配置 API 与路径（开源安全方式）

项目已改为从**环境变量**读取密钥，不再在代码里写明文 Key。

必填（生成演讲稿）：

- `DEEPSEEK_API_KEY`

豆包 TTS（推荐，三选二方式）：

- 方式 A：`DOUBAO_AK` + `DOUBAO_SK` + `DOUBAO_APP_ID`
- 方式 B：`DOUBAO_ACCESS_TOKEN`

可选：

- `FFMPEG_PATH`（FFmpeg 可执行文件绝对路径；不填则默认使用 `ffmpeg`）

Windows PowerShell 示例：

```powershell
# DeepSeek（必填）
$env:DEEPSEEK_API_KEY = "sk-xxxx"

# 豆包（可选，推荐）
$env:DOUBAO_AK = "your_ak"
$env:DOUBAO_SK = "your_sk"
$env:DOUBAO_APP_ID = "your_app_id"

# 或者使用 token（可选）
# $env:DOUBAO_ACCESS_TOKEN = "your_token"

# 若 ffmpeg 未加入 PATH，可显式指定（可选）
# $env:FFMPEG_PATH = "C:\\ffmpeg\\bin\\ffmpeg.exe"
```

如果未配置豆包参数，程序会自动回退到 Edge TTS。

---

## 使用方法

1. 将待处理的 `.ppt` 或 `.pptx` 放入目录：`ppt2video/input_ppts/`
2. 在项目根目录运行：

```bash
python -m ppt2video.main
```

3. 处理完成后查看输出：

- 最终视频：`ppt2video/output/video/`
- 演讲稿 JSON：`ppt2video/output/scripts/`
- 语音文件：`ppt2video/output/audio/`
- 字幕文件：`ppt2video/output/subtitles/`

---

## 常见问题

**1) 提示找不到 FFmpeg**

- 先执行 `ffmpeg -version` 验证是否在 PATH 中。
- 如果不在 PATH，请设置 `FFMPEG_PATH` 指向 `ffmpeg.exe`。

**2) PowerPoint 转图失败**

- 确认安装了 Microsoft PowerPoint 桌面版。
- 确认 PPT 文件未加密、未损坏。
- 先手动启动一次 PowerPoint，关闭弹窗后再运行程序。

**3) 不想每次都重新生成文案**

- 程序会优先读取 `output/scripts/<ppt名>.json`。
- 你可以手动编辑 JSON 里的 `script` 后重新运行。

---

## 项目结构

```text
ppt2video/
├── config.py                  # 配置（环境变量读取、视频参数等）
├── main.py                    # 主入口
├── requirements.txt           # Python 依赖
├── input_ppts/                # 输入 PPT 目录
├── output/                    # 输出目录
│   ├── images/                # 导出的页图
│   ├── scripts/               # 演讲稿 JSON
│   ├── audio/                 # 语音文件
│   ├── subtitles/             # SRT 字幕
│   └── video/                 # 最终 MP4
└── core/
    ├── ppt_parser.py          # 解析 PPT + 调用 PowerPoint 导图
    ├── script_gen.py          # 调用 DeepSeek 生成文案
    ├── tts_engine.py          # 豆包/Edge TTS 合成
    ├── subtitle_gen.py        # 自动字幕切分与时间轴
    └── video_builder.py       # FFmpeg 分段生成与拼接
```

