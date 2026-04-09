import datetime
import os
import re


class SubtitleGenerator:
    def __init__(self, output_dir):
        self.output_dir = output_dir
        os.makedirs(output_dir, exist_ok=True)

    def generate_srt(
        self,
        text,
        duration,
        output_filename,
        start_offset=0.18,
        end_padding=0.10,
        min_caption_duration=0.45,
    ):
        """
        Generate one-page SRT captions from TTS text and audio duration.

        Since current TTS APIs do not return word-level timestamps, we use a
        weighted duration strategy:
        1) split text into readable chunks,
        2) apply a small start offset and tail padding,
        3) allocate per-caption duration by text weight and punctuation pauses.
        """
        clean_text = self._normalize_text(text)
        if not clean_text:
            return None

        audio_duration = float(duration or 0.0)
        if audio_duration <= 0:
            return None

        captions = self._split_text(clean_text)
        if not captions:
            return None

        timeline = self._allocate_timeline(
            captions,
            audio_duration,
            start_offset=start_offset,
            end_padding=end_padding,
            min_caption_duration=min_caption_duration,
        )

        srt_lines = []
        for idx, (start_time, end_time, sentence) in enumerate(timeline, start=1):
            srt_lines.append(f"{idx}")
            srt_lines.append(f"{self._format_time(start_time)} --> {self._format_time(end_time)}")
            srt_lines.append(sentence)
            srt_lines.append("")

        output_path = os.path.join(self.output_dir, output_filename)
        with open(output_path, "w", encoding="utf-8") as f:
            f.write("\n".join(srt_lines).strip() + "\n")

        return output_path

    def _normalize_text(self, text):
        if not text:
            return ""
        # Keep one space for latin words, remove excessive whitespace/newlines.
        text = re.sub(r"\s+", " ", str(text)).strip()
        return text

    def _split_text(self, text, max_len=24):
        # First split by sentence-ending punctuation and keep punctuation marks.
        parts = re.split(r"([。！？；.!?;])", text)
        sentences = []
        current = ""

        for part in parts:
            if not part:
                continue
            current += part
            if re.fullmatch(r"[。！？；.!?;]", part):
                cleaned = current.strip()
                if cleaned:
                    sentences.append(cleaned)
                current = ""

        if current.strip():
            sentences.append(current.strip())

        # Fallback when no punctuation is detected.
        if not sentences:
            sentences = [text]

        # Then split overlong sentences into caption-sized chunks.
        final_sentences = []
        soft_break_marks = "，、,:："

        for sentence in sentences:
            if len(sentence) <= max_len:
                final_sentences.append(sentence)
                continue

            buf = ""
            for ch in sentence:
                buf += ch
                # Prefer breaking around commas for natural rhythm.
                if len(buf) >= max_len and ch in soft_break_marks:
                    final_sentences.append(buf.strip())
                    buf = ""
                    continue
                # Hard break to avoid very long single caption lines.
                if len(buf) >= max_len + 8:
                    final_sentences.append(buf.strip())
                    buf = ""

            if buf.strip():
                final_sentences.append(buf.strip())

        return [s for s in final_sentences if s]

    def _allocate_timeline(
        self,
        sentences,
        duration,
        start_offset=0.18,
        end_padding=0.10,
        min_caption_duration=0.45,
    ):
        total = max(0.1, float(duration))
        count = len(sentences)

        start = max(0.0, float(start_offset or 0.0))
        # Keep at least 50ms available so timestamps stay valid.
        start = min(start, max(0.0, total - 0.05))

        tail = max(0.0, float(end_padding or 0.0))
        end_limit = max(start + 0.05, total - tail)

        available = max(0.05, end_limit - start)

        floor = max(0.05, float(min_caption_duration or 0.0))
        floor = min(floor, available / count)
        floor_total = floor * count
        extra = max(0.0, available - floor_total)

        weights = [self._sentence_weight(s) for s in sentences]
        weight_sum = sum(weights) if sum(weights) > 0 else float(count)

        timeline = []
        cursor = start

        for i, sentence in enumerate(sentences):
            share = weights[i] / weight_sum
            segment_duration = floor + (extra * share)

            if i == count - 1:
                end_time = end_limit
            else:
                end_time = min(end_limit, cursor + segment_duration)

            # Guarantee increasing timestamps.
            if end_time <= cursor:
                end_time = min(end_limit, cursor + 0.05)

            timeline.append((cursor, end_time, sentence))
            cursor = end_time

        # Ensure the last caption lands exactly on end_limit.
        if timeline:
            last_start, _, last_sentence = timeline[-1]
            timeline[-1] = (last_start, end_limit, last_sentence)

        return timeline

    def _sentence_weight(self, sentence):
        # Weight by visible content length + punctuation pause bonus.
        text_only = re.sub(r"[\s，。！？；：、,.!?;:]", "", sentence)
        content_len = max(1, len(text_only))

        pause_bonus = 0.0
        if sentence.endswith(("。", "！", "？", ".", "!", "?")):
            pause_bonus = 1.2
        elif sentence.endswith(("；", ";", "，", ",", "：", ":", "、")):
            pause_bonus = 0.5

        return content_len + pause_bonus

    def _format_time(self, seconds):
        td = datetime.timedelta(seconds=max(0.0, seconds))
        total_seconds = int(td.total_seconds())
        hours = total_seconds // 3600
        minutes = (total_seconds % 3600) // 60
        secs = total_seconds % 60
        millis = int(td.microseconds / 1000)

        return f"{hours:02}:{minutes:02}:{secs:02},{millis:03}"
