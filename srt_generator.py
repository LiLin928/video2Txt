import os


def format_srt_timestamp(seconds: float) -> str:
    """将秒数转换为 SRT 时间格式 HH:MM:SS,mmm"""
    hours = int(seconds // 3600)
    minutes = int((seconds % 3600) // 60)
    secs = int(seconds % 60)
    millis = round((seconds % 1) * 1000)
    return f"{hours:02d}:{minutes:02d}:{secs:02d},{millis:03d}"


def generate_srt(segments: list[dict], output_path: str) -> str:
    """
    将 segments 转换为 SRT 格式并保存

    Args:
        segments: Whisper 输出的分段列表，每项包含 start, end, text
        output_path: SRT 文件保存路径

    Returns:
        生成的 SRT 文件路径
    """
    lines = []

    for i, seg in enumerate(segments, start=1):
        start_time = format_srt_timestamp(seg["start"])
        end_time = format_srt_timestamp(seg["end"])
        text = seg["text"]

        lines.append(str(i))
        lines.append(f"{start_time} --> {end_time}")
        lines.append(text)
        lines.append("")  # 空行分隔

    content = "\n".join(lines)

    with open(output_path, "w", encoding="utf-8") as f:
        f.write(content)

    return output_path