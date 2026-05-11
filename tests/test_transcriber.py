# tests/test_transcriber.py
import os
import wave
import struct
import pytest
from unittest.mock import patch, MagicMock
from transcriber import transcribe_audio


def _create_wav(path, duration_sec=1, sample_rate=16000):
    n_samples = duration_sec * sample_rate
    with wave.open(path, "w") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(sample_rate)
        frames = struct.pack("<" + "h" * n_samples, *([0] * n_samples))
        w.writeframes(frames)


def test_transcribe_audio_returns_dict(tmp_path):
    audio_path = tmp_path / "test.wav"
    _create_wav(str(audio_path))

    mock_result = {
        "text": "测试文字",
        "segments": [{"start": 0.0, "end": 1.0, "text": "测试文字"}],
        "language": "zh",
    }

    with patch("transcriber.whisper") as mock_whisper:
        mock_model = MagicMock()
        mock_model.transcribe.return_value = mock_result
        mock_whisper.load_model.return_value = mock_model

        result = transcribe_audio(str(audio_path), model_size="tiny")

    assert result["text"] == "测试文字"
    assert result["language"] == "zh"
    assert len(result["segments"]) == 1


def test_transcribe_audio_calls_whisper_with_model_size(tmp_path):
    audio_path = tmp_path / "test.wav"
    _create_wav(str(audio_path))

    with patch("transcriber.whisper") as mock_whisper:
        mock_model = MagicMock()
        mock_model.transcribe.return_value = {"text": "", "segments": [], "language": "zh"}
        mock_whisper.load_model.return_value = mock_model

        transcribe_audio(str(audio_path), model_size="base")

    mock_whisper.load_model.assert_called_once_with("base")


def test_transcribe_audio_nonexistent_file():
    with pytest.raises(FileNotFoundError):
        with patch("transcriber.whisper"):
            transcribe_audio("/nonexistent.wav", model_size="tiny")


def test_transcribe_segments_have_timestamps(tmp_path):
    audio_path = tmp_path / "test.wav"
    _create_wav(str(audio_path))

    mock_result = {
        "text": "你好世界",
        "segments": [
            {"start": 0.0, "end": 2.5, "text": "你好"},
            {"start": 2.5, "end": 5.0, "text": "世界"},
        ],
        "language": "zh",
    }

    with patch("transcriber.whisper") as mock_whisper:
        mock_model = MagicMock()
        mock_model.transcribe.return_value = mock_result
        mock_whisper.load_model.return_value = mock_model

        result = transcribe_audio(str(audio_path))

    assert result["segments"][0]["start"] == 0.0
    assert result["segments"][1]["end"] == 5.0
