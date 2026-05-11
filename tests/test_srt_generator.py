import os
import pytest
from srt_generator import generate_srt, format_srt_timestamp


def test_format_srt_timestamp_zero():
    assert format_srt_timestamp(0.0) == "00:00:00,000"


def test_format_srt_timestamp_seconds():
    assert format_srt_timestamp(15.5) == "00:00:15,500"


def test_format_srt_timestamp_minutes():
    assert format_srt_timestamp(65.123) == "00:01:05,123"


def test_format_srt_timestamp_hours():
    assert format_srt_timestamp(3661.999) == "01:01:01,999"


def test_generate_srt_basic(tmp_path):
    segments = [
        {"start": 0.0, "end": 15.0, "text": "大家好，今天我们来讨论项目的进度情况。"},
        {"start": 15.0, "end": 30.0, "text": "首先，上个月我们完成了第一阶段的开发。"},
    ]
    output_path = str(tmp_path / "test.srt")

    result = generate_srt(segments, output_path)

    assert result == output_path
    assert os.path.exists(output_path)

    with open(output_path, "r", encoding="utf-8") as f:
        content = f.read()

    assert "1\n" in content
    assert "00:00:00,000 --> 00:00:15,000" in content
    assert "大家好" in content
    assert "2\n" in content
    assert "00:00:15,000 --> 00:00:30,000" in content
    assert "第一阶段" in content


def test_generate_srt_empty_segments(tmp_path):
    segments = []
    output_path = str(tmp_path / "empty.srt")

    result = generate_srt(segments, output_path)

    assert os.path.exists(output_path)
    with open(output_path, "r", encoding="utf-8") as f:
        content = f.read()
    assert content == ""


def test_generate_srt_preserves_newlines_in_text(tmp_path):
    segments = [
        {"start": 0.0, "end": 10.0, "text": "第一行\n第二行"},
    ]
    output_path = str(tmp_path / "multiline.srt")

    generate_srt(segments, output_path)

    with open(output_path, "r", encoding="utf-8") as f:
        content = f.read()

    # SRT 中文字内换行应保留
    assert "第一行\n第二行" in content