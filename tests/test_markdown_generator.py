# tests/test_markdown_generator.py
from markdown_generator import generate_markdown, format_timestamp


def test_format_timestamp():
    assert format_timestamp(0) == "00:00"
    assert format_timestamp(65) == "01:05"
    assert format_timestamp(3661) == "01:01:01"


def test_generate_markdown_basic():
    metadata = {
        "filename": "meeting.mp4",
        "language": "zh",
        "model": "tiny",
    }
    segments = [
        {"start": 0.0, "end": 15.0, "text": "大家好，今天我们来讨论项目的进度情况。"},
        {"start": 15.0, "end": 30.0, "text": "首先，上个月我们完成了第一阶段的开发。"},
    ]

    result = generate_markdown(segments, metadata)

    assert "# 视频转录：meeting.mp4" in result
    assert "**源文件**: meeting.mp4" in result
    assert "**语言**: zh" in result
    assert "[00:00 - 00:15]" in result
    assert "大家好" in result
    assert "[00:15 - 00:30]" in result
    assert "第一阶段" in result
    assert "由 VideoTXT 自动生成" in result


def test_generate_markdown_with_translation():
    metadata = {
        "filename": "presentation.mp4",
        "language": "en",
        "model": "base",
        "translated": True,
    }
    segments = [
        {"start": 0.0, "end": 10.0, "text": "Hello everyone", "translation": "大家好"},
    ]

    result = generate_markdown(segments, metadata)

    assert "Hello everyone" in result
    assert "大家好" in result
    assert "**语言**: en (已翻译)" in result


def test_generate_markdown_empty_segments():
    metadata = {"filename": "empty.mp4", "language": "zh", "model": "tiny"}
    result = generate_markdown([], metadata)
    assert "# 视频转录：empty.mp4" in result
    assert "## 转录内容" in result
