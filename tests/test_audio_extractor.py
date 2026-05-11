# tests/test_audio_extractor.py
import os
import wave
import struct
import pytest
from audio_extractor import extract_audio


def _create_wav(path, duration_sec=1, sample_rate=16000):
    """创建一个静音 WAV 测试文件"""
    n_samples = duration_sec * sample_rate
    with wave.open(path, "w") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(sample_rate)
        frames = struct.pack("<" + "h" * n_samples, *([0] * n_samples))
        w.writeframes(frames)


def test_extract_audio_from_wav(tmp_path):
    src = tmp_path / "test.wav"
    out_dir = tmp_path / "audio"
    out_dir.mkdir()
    _create_wav(str(src))
    result = extract_audio(str(src), str(out_dir))
    assert os.path.exists(result)
    assert result.endswith(".wav")


def test_extract_audio_output_format(tmp_path):
    src = tmp_path / "test.wav"
    out_dir = tmp_path / "audio"
    out_dir.mkdir()
    _create_wav(str(src))
    result = extract_audio(str(src), str(out_dir))
    with wave.open(result, "r") as w:
        assert w.getnchannels() == 1
        assert w.getframerate() == 16000


def test_extract_audio_nonexistent_file(tmp_path):
    with pytest.raises(FileNotFoundError):
        extract_audio("/nonexistent/file.mp4", str(tmp_path))
