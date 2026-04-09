import os
import shutil
import subprocess

from config import FFMPEG_PATH, VIDEO_WIDTH, VIDEO_HEIGHT, VIDEO_FPS, VIDEO_BITRATE


class VideoBuilder:
    def __init__(self, output_dir):
        self.output_dir = output_dir
        self.temp_dir = os.path.join(output_dir, "temp")
        self.ffmpeg_path = self._resolve_ffmpeg_path()
        os.makedirs(self.temp_dir, exist_ok=True)

    @staticmethod
    def check_dependencies():
        """检查依赖是否安装"""
        if os.path.isabs(FFMPEG_PATH) and os.path.exists(FFMPEG_PATH):
            return []
        if shutil.which(FFMPEG_PATH):
            return []
        if FFMPEG_PATH.lower() != "ffmpeg" and shutil.which("ffmpeg"):
            return []
        if FFMPEG_PATH.lower() == "ffmpeg":
            return ["FFmpeg (命令: ffmpeg) - 用于视频合成"]
        if os.path.isabs(FFMPEG_PATH):
            return [f"FFmpeg 路径不存在: {FFMPEG_PATH}"]
        return [f"FFmpeg 命令不可用: {FFMPEG_PATH}"]

    @staticmethod
    def _resolve_ffmpeg_path():
        if os.path.isabs(FFMPEG_PATH) and os.path.exists(FFMPEG_PATH):
            return FFMPEG_PATH
        if shutil.which(FFMPEG_PATH):
            return FFMPEG_PATH
        if FFMPEG_PATH.lower() != "ffmpeg" and shutil.which("ffmpeg"):
            return "ffmpeg"
        return FFMPEG_PATH

    def build_video(self, slides_data, output_filename):
        """
        合成视频
        :param slides_data: list of dict, [{'image_path': '...', 'audio_path': '...', 'duration': 10.5, 'subtitle_path': '...'}]
        :param output_filename: 最终输出文件名 (不含路径)
        :return: bool
        """
        slide_videos = []

        print("开始生成分段视频...")
        for i, slide in enumerate(slides_data):
            image_path = slide["image_path"]
            audio_path = slide["audio_path"]
            duration = slide["duration"]
            subtitle_path = slide.get("subtitle_path")

            # 确保时长至少为0.1秒，避免ffmpeg错误
            if duration < 0.1:
                duration = 0.1

            # 生成单个slide的视频片段
            slide_video_path = os.path.join(self.temp_dir, f"slide_{i}.mp4")

            fade_duration = 0.5
            # 基础滤镜：缩放 + 填充 + 淡入淡出
            filters = (
                f"scale={VIDEO_WIDTH}:{VIDEO_HEIGHT}:force_original_aspect_ratio=decrease,"
                f"pad={VIDEO_WIDTH}:{VIDEO_HEIGHT}:(ow-iw)/2:(oh-ih)/2,setsar=1"
            )

            if duration > fade_duration * 2:
                filters += f",fade=t=in:st=0:d={fade_duration},fade=t=out:st={duration-fade_duration}:d={fade_duration}"
            elif duration > fade_duration:
                filters += f",fade=t=in:st=0:d={fade_duration}"

            # 如果有字幕，添加字幕滤镜
            if subtitle_path and os.path.exists(subtitle_path):
                # 转换路径格式以适应FFmpeg
                sub_path_fixed = subtitle_path.replace("\\", "/").replace(":", "\\:")
                # subtitles滤镜 + 字幕样式
                filters += (
                    ",subtitles='"
                    + sub_path_fixed
                    + "':force_style='FontSize=24,PrimaryColour=&H00FFFFFF,OutlineColour=&H00000000,"
                    + "BorderStyle=1,Outline=1,Shadow=0,MarginV=30'"
                )

            cmd = [
                self.ffmpeg_path,
                "-y",
                "-loop",
                "1",
                "-i",
                image_path,
                "-i",
                audio_path,
                "-c:v",
                "libx264",
                "-c:a",
                "aac",
                "-b:v",
                VIDEO_BITRATE,
                "-r",
                str(VIDEO_FPS),
                "-vf",
                filters,
                "-t",
                str(duration),
                "-pix_fmt",
                "yuv420p",
                slide_video_path,
            ]

            # 如果音频文件大小为0或不存在，生成无声视频
            if not os.path.exists(audio_path) or os.path.getsize(audio_path) == 0:
                print(f"  - 第{i + 1}页音频无效，生成静音视频")
                cmd = [
                    self.ffmpeg_path,
                    "-y",
                    "-loop",
                    "1",
                    "-i",
                    image_path,
                    "-f",
                    "lavfi",
                    "-i",
                    "anullsrc=channel_layout=stereo:sample_rate=44100",
                    "-c:v",
                    "libx264",
                    "-c:a",
                    "aac",
                    "-b:v",
                    VIDEO_BITRATE,
                    "-r",
                    str(VIDEO_FPS),
                    "-vf",
                    filters,
                    "-t",
                    str(duration),
                    "-pix_fmt",
                    "yuv420p",
                    slide_video_path,
                ]

            try:
                subprocess.run(cmd, check=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
                slide_videos.append(slide_video_path)
                print(f"  - 第{i + 1}页视频片段生成完毕")
            except subprocess.CalledProcessError as e:
                print(f"  - 第{i + 1}页视频生成失败: {e}")
                if e.stderr:
                    print(f"    FFmpeg错误: {e.stderr.decode('utf-8', errors='ignore')}")
                return False

        # 合并所有分段
        print("开始合并视频...")
        list_file_path = os.path.join(self.temp_dir, "files.txt")
        with open(list_file_path, "w", encoding="utf-8") as f:
            for video in slide_videos:
                f.write(f"file '{video.replace(os.sep, '/')}'\n")

        final_output_path = os.path.join(self.output_dir, output_filename)

        concat_cmd = [
            self.ffmpeg_path,
            "-y",
            "-f",
            "concat",
            "-safe",
            "0",
            "-i",
            list_file_path,
            "-c",
            "copy",
            final_output_path,
        ]

        try:
            subprocess.run(concat_cmd, check=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
            print(f"视频合成成功: {final_output_path}")
            # self._cleanup(slide_videos + [list_file_path])
            return True
        except subprocess.CalledProcessError as e:
            print(f"视频合并失败: {e}")
            if e.stderr:
                print(f"    FFmpeg错误: {e.stderr.decode('utf-8', errors='ignore')}")
            return False

    def _cleanup(self, files):
        for f in files:
            try:
                if os.path.exists(f):
                    os.remove(f)
            except Exception:
                pass
