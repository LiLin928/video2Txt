# tests/test_processor.py
import os
import pytest
from unittest.mock import patch, MagicMock
from processor import VideoProcessor


@pytest.fixture
def processor(tmp_path):
    from database import Database
    db_path = str(tmp_path / "test.db")
    db = Database(db_path)
    db.init_db()
    upload_dir = str(tmp_path / "videos")
    audio_dir = str(tmp_path / "audio")
    result_dir = str(tmp_path / "results")
    os.makedirs(upload_dir, exist_ok=True)
    os.makedirs(audio_dir, exist_ok=True)
    os.makedirs(result_dir, exist_ok=True)

    p = VideoProcessor(db, upload_dir, audio_dir, result_dir)
    yield p
    db.close()


def test_create_task(processor):
    task_id = processor.create_task("test.mp4")
    task = processor.db.get_task(task_id)
    assert task["filename"] == "test.mp4"
    assert task["status"] == "pending"


def test_process_task_calls_modules_in_order(processor):
    task_id = processor.create_task("test.mp4")
    processor.db.update_task(task_id, video_path="/fake/test.mp4")

    with patch("processor.extract_audio") as mock_extract, \
         patch("processor.transcribe_audio") as mock_transcribe, \
         patch("processor.translate_text") as mock_translate, \
         patch("processor.generate_markdown") as mock_md:

        mock_extract.return_value = "/fake/audio.wav"
        mock_transcribe.return_value = {
            "text": "Hello",
            "segments": [{"start": 0.0, "end": 5.0, "text": "Hello"}],
            "language": "en",
        }
        mock_translate.return_value = "你好"
        mock_md.return_value = "# Result"

        processor.process_task(task_id, whisper_model="tiny", language_preference="chinese_and_translate", baidu_app_id="id", baidu_secret_key="key")

    mock_extract.assert_called_once()
    mock_transcribe.assert_called_once()
    mock_translate.assert_called_once()
    mock_md.assert_called_once()


def test_process_task_skips_translation_for_chinese(processor):
    task_id = processor.create_task("test.mp4")
    processor.db.update_task(task_id, video_path="/fake/test.mp4")

    with patch("processor.extract_audio") as mock_extract, \
         patch("processor.transcribe_audio") as mock_transcribe, \
         patch("processor.translate_text") as mock_translate, \
         patch("processor.generate_markdown") as mock_md:

        mock_extract.return_value = "/fake/audio.wav"
        mock_transcribe.return_value = {
            "text": "你好",
            "segments": [{"start": 0.0, "end": 5.0, "text": "你好"}],
            "language": "zh",
        }
        mock_md.return_value = "# Result"

        processor.process_task(task_id, whisper_model="tiny", language_preference="chinese_and_translate")

    mock_translate.assert_not_called()


def test_process_task_marks_completed(processor):
    task_id = processor.create_task("test.mp4")
    processor.db.update_task(task_id, video_path="/fake/test.mp4")

    with patch("processor.extract_audio") as mock_extract, \
         patch("processor.transcribe_audio") as mock_transcribe, \
         patch("processor.generate_markdown") as mock_md:

        mock_extract.return_value = "/fake/audio.wav"
        mock_transcribe.return_value = {
            "text": "你好",
            "segments": [{"start": 0.0, "end": 5.0, "text": "你好"}],
            "language": "zh",
        }
        mock_md.return_value = "# Result"

        processor.process_task(task_id)

    task = processor.db.get_task(task_id)
    assert task["status"] == "completed"
    assert task["progress"] == 100


def test_process_task_handles_error(processor):
    task_id = processor.create_task("test.mp4")
    processor.db.update_task(task_id, video_path="/fake/test.mp4")

    with patch("processor.extract_audio", side_effect=RuntimeError("ffmpeg failed")):
        processor.process_task(task_id)

    task = processor.db.get_task(task_id)
    assert task["status"] == "failed"


def test_process_task_generates_srt(processor):
    task_id = processor.create_task("test.mp4")
    processor.db.update_task(task_id, video_path="/fake/test.mp4")

    with patch("processor.extract_audio") as mock_extract, \
         patch("processor.transcribe_audio") as mock_transcribe, \
         patch("processor.generate_srt") as mock_srt, \
         patch("processor.generate_markdown") as mock_md:

        mock_extract.return_value = "/fake/audio.wav"
        mock_transcribe.return_value = {
            "text": "你好",
            "segments": [{"start": 0.0, "end": 5.0, "text": "你好"}],
            "language": "zh",
        }
        mock_srt.return_value = "/results/test.srt"
        mock_md.return_value = "# Result"

        processor.process_task(task_id, subtitle_type="soft")

    mock_srt.assert_called_once()
    task = processor.db.get_task(task_id)
    assert task["subtitle_type"] == "soft"
    assert task["srt_path"].endswith("test.srt")


def test_process_task_hard_subtitle_burns_video(processor):
    task_id = processor.create_task("test.mp4")
    processor.db.update_task(task_id, video_path="/fake/test.mp4")

    with patch("processor.extract_audio") as mock_extract, \
         patch("processor.transcribe_audio") as mock_transcribe, \
         patch("processor.generate_srt") as mock_srt, \
         patch("processor.burn_subtitles") as mock_burn, \
         patch("processor.generate_markdown") as mock_md:

        mock_extract.return_value = "/fake/audio.wav"
        mock_transcribe.return_value = {
            "text": "你好",
            "segments": [{"start": 0.0, "end": 5.0, "text": "你好"}],
            "language": "zh",
        }
        mock_srt.return_value = "/results/test.srt"
        mock_burn.return_value = "/results/test_subtitled.mp4"
        mock_md.return_value = "# Result"

        processor.process_task(
            task_id,
            subtitle_type="hard",
            subtitle_style="movie",
            subtitle_distance=8,
        )

    mock_burn.assert_called_once()
    task = processor.db.get_task(task_id)
    assert task["subtitle_type"] == "hard"
    assert task["subtitle_style"] == "movie"
    assert task["subtitle_distance"] == 8
    assert task["hard_video_path"].endswith("test_subtitled.mp4")


def test_process_task_soft_subtitle_skips_burn(processor):
    task_id = processor.create_task("test.mp4")
    processor.db.update_task(task_id, video_path="/fake/test.mp4")

    with patch("processor.extract_audio") as mock_extract, \
         patch("processor.transcribe_audio") as mock_transcribe, \
         patch("processor.generate_srt") as mock_srt, \
         patch("processor.burn_subtitles") as mock_burn, \
         patch("processor.generate_markdown") as mock_md:

        mock_extract.return_value = "/fake/audio.wav"
        mock_transcribe.return_value = {
            "text": "你好",
            "segments": [{"start": 0.0, "end": 5.0, "text": "你好"}],
            "language": "zh",
        }
        mock_srt.return_value = "/results/test.srt"
        mock_md.return_value = "# Result"

        processor.process_task(task_id, subtitle_type="soft")

    mock_burn.assert_not_called()
