import os
import subprocess
import pytest
from unittest.mock import patch, MagicMock
from subtitle_burner import burn_subtitles, get_video_height, PRESET_STYLES


def test_preset_styles_defined():
    assert "simple" in PRESET_STYLES
    assert "dark" in PRESET_STYLES
    assert "movie" in PRESET_STYLES

    # 验证 simple 预设参数
    simple = PRESET_STYLES["simple"]
    assert simple["fontsize"] == 24
    assert simple["primary_colour"] == "&HFFFFFF"

    # 验证 dark 预设参数
    dark = PRESET_STYLES["dark"]
    assert dark["fontsize"] == 24
    assert "back_colour" in dark

    # 验证 movie 预设参数
    movie = PRESET_STYLES["movie"]
    assert movie["fontsize"] == 32
    assert movie["outline"] == 2


def test_get_video_height():
    mock_result = MagicMock()
    mock_result.stdout = "720\n"
    mock_result.returncode = 0

    with patch("subprocess.run", return_value=mock_result):
        height = get_video_height("/fake/video.mp4")

    assert height == 720


def test_burn_subtitles_calls_ffmpeg(tmp_path):
    video_path = str(tmp_path / "test.mp4")
    srt_path = str(tmp_path / "test.srt")
    output_path = str(tmp_path / "output.mp4")

    # 创建空文件
    open(video_path, "w").close()
    open(srt_path, "w").close()

    mock_result = MagicMock()
    mock_result.returncode = 0
    mock_result.stderr = ""

    mock_height_result = MagicMock()
    mock_height_result.stdout = "720\n"
    mock_height_result.returncode = 0

    with patch("subprocess.run", side_effect=[mock_height_result, mock_result]):
        with patch("subtitle_burner.os.path.exists", return_value=True):
            result = burn_subtitles(video_path, srt_path, output_path, preset="simple", bottom_distance=10)

    assert result == output_path


def test_burn_subtitles_ffmpeg_error(tmp_path):
    video_path = str(tmp_path / "test.mp4")
    srt_path = str(tmp_path / "test.srt")
    output_path = str(tmp_path / "output.mp4")

    open(video_path, "w").close()
    open(srt_path, "w").close()

    mock_height_result = MagicMock()
    mock_height_result.stdout = "720\n"
    mock_height_result.returncode = 0

    mock_result = MagicMock()
    mock_result.returncode = 1
    mock_result.stderr = "ffmpeg error"

    with patch("subprocess.run", side_effect=[mock_height_result, mock_result]):
        with pytest.raises(RuntimeError, match="ffmpeg"):
            burn_subtitles(video_path, srt_path, output_path)


def test_burn_subtitles_invalid_preset(tmp_path):
    video_path = str(tmp_path / "test.mp4")
    srt_path = str(tmp_path / "test.srt")
    output_path = str(tmp_path / "output.mp4")

    open(video_path, "w").close()
    open(srt_path, "w").close()

    mock_height_result = MagicMock()
    mock_height_result.stdout = "720\n"
    mock_height_result.returncode = 0

    mock_result = MagicMock()
    mock_result.returncode = 0

    # 无效预设应使用 simple
    with patch("subprocess.run", side_effect=[mock_height_result, mock_result]):
        with patch("subtitle_burner.os.path.exists", return_value=True):
            result = burn_subtitles(video_path, srt_path, output_path, preset="invalid")

    assert result == output_path