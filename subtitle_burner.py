import os
import subprocess


PRESET_STYLES = {
    "simple": {
        "fontsize": 24,
        "primary_colour": "&HFFFFFF",
        "outline": 0,
    },
    "dark": {
        "fontsize": 24,
        "primary_colour": "&HFFFFFF",
        "back_colour": "&H80000000",
        "outline": 0,
    },
    "movie": {
        "fontsize": 32,
        "primary_colour": "&HFFFFFF",
        "outline": 2,
        "outline_colour": "&H000000",
    },
}


def get_video_height(video_path: str) -> int:
    """使用 ffprobe 获取视频高度"""
    cmd = [
        "ffprobe", "-v", "error",
        "-select_streams", "v:0",
        "-show_entries", "stream=height",
        "-of", "csv=p=0",
        video_path
    ]
    result = subprocess.run(cmd, capture_output=True, text=True)
    return int(result.stdout.strip())


def burn_subtitles(
    video_path: str,
    srt_path: str,
    output_path: str,
    preset: str = "simple",
    bottom_distance: int = 10,
) -> str:
    """
    将字幕烧录到视频中

    Args:
        video_path: 原视频路径
        srt_path: SRT 字幕文件路径
        output_path: 输出视频路径
        preset: 预设样式名称 (simple/dark/movie)
        bottom_distance: 底部距离百分比 (8/10/15)

    Returns:
        生成的视频文件路径

    Raises:
        RuntimeError: ffmpeg 执行失败
    """
    style = PRESET_STYLES.get(preset, PRESET_STYLES["simple"])

    video_height = get_video_height(video_path)
    margin_v = int(video_height * bottom_distance / 100)

    # 构建 force_style 参数
    style_params = []
    style_params.append(f"Fontsize={style['fontsize']}")
    style_params.append(f"PrimaryColour={style['primary_colour']}")
    style_params.append(f"MarginV={margin_v}")

    if "back_colour" in style:
        style_params.append(f"BackColour={style['back_colour']}")

    if style.get("outline", 0) > 0:
        style_params.append(f"Outline={style['outline']}")
        if "outline_colour" in style:
            style_params.append(f"OutlineColour={style['outline_colour']}")

    force_style = ",".join(style_params)

    # Windows 下路径处理：反斜杠转正斜杠，冒号转义
    srt_path_for_filter = srt_path.replace("\\", "/").replace(":", "\\:")

    cmd = [
        "ffmpeg",
        "-i", video_path,
        "-vf", f"subtitles='{srt_path_for_filter}':force_style='{force_style}'",
        "-c:a", "copy",
        "-y",
        output_path,
    ]

    result = subprocess.run(cmd, capture_output=True, text=True)

    if result.returncode != 0:
        raise RuntimeError(f"ffmpeg 烧录字幕失败: {result.stderr}")

    if not os.path.exists(output_path):
        raise RuntimeError(f"视频文件未生成: {output_path}")

    return output_path