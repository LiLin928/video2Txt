import os

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
UPLOAD_DIR = os.path.join(BASE_DIR, "videos")
AUDIO_DIR = os.path.join(BASE_DIR, "audio")
RESULT_DIR = os.path.join(BASE_DIR, "results")
DB_PATH = os.path.join(BASE_DIR, "video_txt.db")

ALLOWED_EXTENSIONS = {"mp4", "avi", "mkv", "mov", "webm"}
MAX_CONTENT_LENGTH = 2 * 1024 * 1024 * 1024  # 2GB

DEFAULT_SETTINGS = {
    "whisper_model": "tiny",
    "translate_api": "baidu",
    "baidu_app_id": "",
    "baidu_secret_key": "",
    "output_dir": RESULT_DIR,
    "language_preference": "chinese_only",
    # 字幕配置
    "default_subtitle_type": "soft",
    "default_subtitle_style": "simple",
    "default_subtitle_distance": "10",
}


def ensure_dirs():
    for d in [UPLOAD_DIR, AUDIO_DIR, RESULT_DIR]:
        os.makedirs(d, exist_ok=True)
