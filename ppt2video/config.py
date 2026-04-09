import os


def _env(name, default=""):
    value = os.getenv(name, default)
    return value.strip() if isinstance(value, str) else value


# API credentials (read from environment variables)
DEEPSEEK_API_KEY = _env("DEEPSEEK_API_KEY")
DOUBAO_AK = _env("DOUBAO_AK")  # Access Key
DOUBAO_SK = _env("DOUBAO_SK")  # Secret Key
DOUBAO_APP_ID = _env("DOUBAO_APP_ID")  # App ID
# Optional: use token auth instead of AK/SK
DOUBAO_ACCESS_TOKEN = _env("DOUBAO_ACCESS_TOKEN")

# Optional: custom FFmpeg executable path
FFMPEG_PATH = _env("FFMPEG_PATH", "ffmpeg")

# Paths
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
INPUT_DIR = os.path.join(BASE_DIR, "input_ppts")
OUTPUT_DIR = os.path.join(BASE_DIR, "output")

# Ensure output sub-directories exist
os.makedirs(os.path.join(OUTPUT_DIR, "scripts"), exist_ok=True)
os.makedirs(os.path.join(OUTPUT_DIR, "audio"), exist_ok=True)
os.makedirs(os.path.join(OUTPUT_DIR, "video"), exist_ok=True)
os.makedirs(os.path.join(OUTPUT_DIR, "subtitles"), exist_ok=True)

# Video settings
VIDEO_WIDTH = 1920
VIDEO_HEIGHT = 1080
VIDEO_FPS = 30
VIDEO_BITRATE = "3000k"

# TTS settings
TTS_VOICE = "zh_female_qingxin"  # Doubao voice
TTS_SPEED = 1.0

# Subtitle timing tuning (seconds)
SUBTITLE_START_OFFSET = 0.18
SUBTITLE_END_PADDING = 0.10
SUBTITLE_MIN_DURATION = 0.45

# DeepSeek model settings
DEEPSEEK_MODEL = "deepseek-chat"
DEEPSEEK_BASE_URL = "https://api.deepseek.com"
