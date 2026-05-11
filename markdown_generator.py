# markdown_generator.py
from datetime import datetime


def format_timestamp(seconds: float) -> str:
    """将秒数格式化为 HH:MM:SS 或 MM:SS"""
    total = int(seconds)
    hours, remainder = divmod(total, 3600)
    minutes, secs = divmod(remainder, 60)
    if hours > 0:
        return f"{hours:02d}:{minutes:02d}:{secs:02d}"
    return f"{minutes:02d}:{secs:02d}"


def generate_markdown(segments: list[dict], metadata: dict) -> str:
    """生成带时间戳的 Markdown 文件"""
    filename = metadata.get("filename", "unknown")
    language = metadata.get("language", "unknown")
    model = metadata.get("model", "tiny")
    translated = metadata.get("translated", False)
    now = datetime.now().strftime("%Y-%m-%d %H:%M")

    lang_display = f"{language} (已翻译)" if translated else language

    lines = [
        f"# 视频转录：{filename}",
        "",
        "## 元信息",
        f"- **源文件**: {filename}",
        f"- **语言**: {lang_display}",
        f"- **处理时间**: {now}",
        f"- **模型**: Whisper {model}",
        "",
        "---",
        "",
        "## 转录内容",
        "",
    ]

    for seg in segments:
        start = format_timestamp(seg["start"])
        end = format_timestamp(seg["end"])
        lines.append(f"[{start} - {end}]")
        lines.append(seg["text"])
        if "translation" in seg and seg["translation"]:
            lines.append(seg["translation"])
        lines.append("")

    lines.extend([
        "---",
        "",
        "*由 VideoTXT 自动生成*",
    ])

    return "\n".join(lines)
