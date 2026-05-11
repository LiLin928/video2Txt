# audio_extractor.py
import os
import shutil
import subprocess


def _find_ffmpeg() -> str:
    """查找 ffmpeg 可执行文件路径"""
    # 1. 先在 PATH 中查找
    ffmpeg = shutil.which("ffmpeg")
    if ffmpeg:
        return ffmpeg

    # 2. 在 WinGet 安装目录中查找
    local_app_data = os.environ.get("LOCALAPPDATA", "")
    if local_app_data:
        winget_dir = os.path.join(local_app_data, "Microsoft", "WinGet", "Packages")
        if os.path.isdir(winget_dir):
            for entry in os.listdir(winget_dir):
                if "ffmpeg" in entry.lower():
                    candidate = os.path.join(winget_dir, entry)
                    # 搜索子目录中的 bin/ffmpeg.exe
                    for root, dirs, files in os.walk(candidate):
                        for f in files:
                            if f.lower() == "ffmpeg.exe":
                                return os.path.join(root, f)

    raise FileNotFoundError(
        "未找到 ffmpeg，请确保已安装 ffmpeg 并添加到系统 PATH"
    )


def extract_audio(video_path: str, output_dir: str) -> str:
    """使用 ffmpeg 提取音频为 16kHz 单声道 WAV 格式"""
    if not os.path.exists(video_path):
        raise FileNotFoundError(f"视频文件不存在: {video_path}")

    basename = os.path.splitext(os.path.basename(video_path))[0]
    output_path = os.path.join(output_dir, f"{basename}.wav")

    ffmpeg_path = _find_ffmpeg()

    cmd = [
        ffmpeg_path,
        "-i", video_path,
        "-vn",
        "-acodec", "pcm_s16le",
        "-ar", "16000",
        "-ac", "1",
        "-y",
        output_path,
    ]

    result = subprocess.run(
        cmd,
        capture_output=True,
        text=True,
    )

    if result.returncode != 0:
        raise RuntimeError(f"ffmpeg 失败: {result.stderr}")

    if not os.path.exists(output_path):
        raise RuntimeError(f"音频文件未生成: {output_path}")

    return output_path
