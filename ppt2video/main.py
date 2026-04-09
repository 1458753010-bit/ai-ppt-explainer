import json
import os
import sys
import traceback

# Add project root to Python path.
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from mutagen.mp3 import MP3

from config import (
    INPUT_DIR,
    OUTPUT_DIR,
    SUBTITLE_END_PADDING,
    SUBTITLE_MIN_DURATION,
    SUBTITLE_START_OFFSET,
)
from core.ppt_parser import PPTParser
from core.script_gen import ScriptGenerator
from core.subtitle_gen import SubtitleGenerator
from core.tts_engine import TTSEngine
from core.video_builder import VideoBuilder


def _load_or_generate_scripts(ppt_name, slides_content):
    scripts_dir = os.path.join(OUTPUT_DIR, "scripts")
    os.makedirs(scripts_dir, exist_ok=True)

    script_path = os.path.join(scripts_dir, f"{ppt_name}.json")
    scripts = []

    if os.path.exists(script_path):
        print("[2/5] 检测到已有演讲稿，直接读取...")
        try:
            with open(script_path, "r", encoding="utf-8") as f:
                scripts = json.load(f)
        except Exception as exc:
            print(f"读取演讲稿失败: {exc}，将重新生成")
            scripts = []

    if scripts:
        return scripts

    print("[2/5] 调用 DeepSeek 生成演讲稿...")
    script_gen = ScriptGenerator()
    scripts = script_gen.generate_script(slides_content)

    if not scripts:
        return []

    with open(script_path, "w", encoding="utf-8") as f:
        json.dump(scripts, f, ensure_ascii=False, indent=2)
    print(f"演讲稿已保存: {script_path}")

    return scripts


def _find_script_for_page(scripts, page_num):
    for item in scripts:
        if item.get("page") == page_num:
            return item.get("script", "")
    return ""


def process_ppt(ppt_path):
    ppt_name = os.path.splitext(os.path.basename(ppt_path))[0]
    print(f"\n========== 开始处理: {ppt_name} ==========")

    # 1) Parse PPT content and export slide images.
    print("[1/5] 解析 PPT 文本并导出图片...")
    parser = PPTParser(ppt_path)
    slides_content = parser.extract_text()
    if not slides_content:
        print("PPT 解析失败或内容为空")
        return

    image_dir = os.path.join(OUTPUT_DIR, "images", ppt_name)
    os.makedirs(image_dir, exist_ok=True)
    image_paths = parser.convert_to_images(image_dir)
    if not image_paths:
        print("PPT 转图片失败")
        return

    if len(slides_content) != len(image_paths):
        print(
            f"警告: 文本页数({len(slides_content)}) 与图片页数({len(image_paths)}) 不一致，"
            "将按最小值继续"
        )
        min_len = min(len(slides_content), len(image_paths))
        slides_content = slides_content[:min_len]
        image_paths = image_paths[:min_len]

    # 2) Prepare scripts.
    scripts = _load_or_generate_scripts(ppt_name, slides_content)
    if not scripts:
        print("演讲稿生成失败")
        return

    # 3) TTS + subtitles.
    print("[3/5] 调用 TTS 生成语音并制作字幕...")
    tts_engine = TTSEngine()

    audio_dir = os.path.join(OUTPUT_DIR, "audio", ppt_name)
    os.makedirs(audio_dir, exist_ok=True)

    subtitle_dir = os.path.join(OUTPUT_DIR, "subtitles", ppt_name)
    sub_gen = SubtitleGenerator(subtitle_dir)

    slides_data = []

    for idx, image_path in enumerate(image_paths, start=1):
        script_text = _find_script_for_page(scripts, idx)
        if not script_text:
            print(f"  - 警告: 第 {idx} 页没有对应演讲稿，跳过")
            continue

        audio_filename = f"{ppt_name}_page_{idx}.mp3"
        audio_path = os.path.join(audio_dir, audio_filename)

        duration = 0.0
        if os.path.exists(audio_path):
            try:
                duration = MP3(audio_path).info.length
                print(f"  - 第 {idx} 页语音已存在，复用")
            except Exception:
                duration = 0.0

        if duration <= 0:
            print(f"  - 正在生成第 {idx} 页语音...")
            success, duration = tts_engine.generate_audio(script_text, audio_path)
            if not success or duration <= 0:
                print(f"  - 第 {idx} 页语音生成失败")
                continue

        print(f"  - 正在生成第 {idx} 页字幕...")
        srt_filename = f"{ppt_name}_page_{idx}.srt"
        subtitle_path = sub_gen.generate_srt(
            script_text,
            duration,
            srt_filename,
            start_offset=SUBTITLE_START_OFFSET,
            end_padding=SUBTITLE_END_PADDING,
            min_caption_duration=SUBTITLE_MIN_DURATION,
        )

        slides_data.append(
            {
                "image_path": image_path,
                "audio_path": audio_path,
                "duration": duration,
                "page": idx,
                "subtitle_path": subtitle_path,
            }
        )

    if not slides_data:
        print("没有生成有效语音片段，无法合成视频")
        return

    # 4) Build final video.
    print("[4/5] 合成最终视频...")
    video_builder = VideoBuilder(os.path.join(OUTPUT_DIR, "video"))
    video_filename = f"{ppt_name}.mp4"

    if video_builder.build_video(slides_data, video_filename):
        print(f"========== 处理完成: {video_filename} ==========")
    else:
        print("========== 视频合成失败 ==========")


def main():
    # Validate dependencies.
    missing_deps = []
    missing_deps.extend(PPTParser.check_dependencies())
    missing_deps.extend(VideoBuilder.check_dependencies())

    if missing_deps:
        print("\n" + "=" * 50)
        print("错误：检测到缺失关键依赖")
        print("=" * 50)
        for dep in missing_deps:
            print(f"  [X] {dep}")
        print("\n请先安装后重试。")
        print("参考下载地址:")
        print("  - LibreOffice: https://www.libreoffice.org/download/")
        print("  - Poppler (Windows): https://github.com/oschwartz10612/poppler-windows/releases/")
        print("  - FFmpeg: https://ffmpeg.org/download.html")
        print("=" * 50 + "\n")
        return

    if not os.path.exists(INPUT_DIR):
        os.makedirs(INPUT_DIR)
        print(f"已创建输入目录: {INPUT_DIR}")
        print("请将 PPT 文件放入该目录后重试")
        return

    ppt_files = [f for f in os.listdir(INPUT_DIR) if f.lower().endswith((".pptx", ".ppt"))]

    if not ppt_files:
        print(f"输入目录 {INPUT_DIR} 为空，请放入 PPT 文件")
        return

    print(f"发现 {len(ppt_files)} 个 PPT 文件")

    for ppt_file in ppt_files:
        ppt_path = os.path.join(INPUT_DIR, ppt_file)
        try:
            process_ppt(ppt_path)
        except Exception as exc:
            print(f"处理 {ppt_file} 时发生异常: {exc}")
            traceback.print_exc()


if __name__ == "__main__":
    main()
