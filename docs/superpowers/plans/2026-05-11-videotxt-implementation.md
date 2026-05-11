# VideoTXT 实现计划

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** 构建一个本地视频转文字工具，支持上传视频、提取音频、语音识别、外语翻译为中文，输出 Markdown 格式。

**Architecture:** Flask 后端提供 REST API，Vue 3 (CDN) 前端通过轮询获取进度。处理流程：视频 → ffmpeg 提取音频 → Whisper 识别 → (可选)翻译 API → Markdown 输出。SQLite 存储任务和设置。

**Tech Stack:** Python 3.10, uv, Flask 3.x, openai-whisper, ffmpeg, Vue 3 (CDN), SQLite, requests, 百度翻译 API

---

## 文件结构

| 文件 | 职责 |
|------|------|
| `pyproject.toml` | uv 项目配置与依赖 |
| `config.py` | 应用配置常量与路径 |
| `database.py` | SQLite 数据库操作（任务表 + 设置表） |
| `audio_extractor.py` | ffmpeg 音频提取 |
| `transcriber.py` | Whisper 语音识别 |
| `translator.py` | 百度翻译 API 调用 |
| `markdown_generator.py` | Markdown 结果生成 |
| `processor.py` | 处理流程编排（组合上述模块） |
| `app.py` | Flask 主程序 + API 路由 |
| `templates/index.html` | 单页 HTML 模板（含 Vue 挂载点） |
| `static/css/style.css` | 全局样式 |
| `static/js/app.js` | Vue 3 应用 |
| `tests/test_database.py` | 数据库模块测试 |
| `tests/test_audio_extractor.py` | 音频提取测试 |
| `tests/test_transcriber.py` | 语音识别测试 |
| `tests/test_translator.py` | 翻译模块测试 |
| `tests/test_markdown_generator.py` | Markdown 生成测试 |
| `tests/test_api.py` | Flask API 集成测试 |

---

### Task 1: 项目初始化

**Files:**
- Create: `pyproject.toml`
- Create: `config.py`
- Create: `videos/`, `audio/`, `results/` 目录

- [ ] **Step 1: 创建 pyproject.toml**

```toml
[project]
name = "video-txt"
version = "0.1.0"
description = "视频转文字工具"
requires-python = ">=3.10"
dependencies = [
    "flask>=3.0",
    "openai-whisper",
    "requests>=2.31",
]

[project.optional-dependencies]
dev = [
    "pytest>=8.0",
    "pytest-cov",
]
```

- [ ] **Step 2: 安装依赖**

Run: `cd D:/4-MyProject/video_txt && uv sync --extra dev`
Expected: 成功安装所有依赖

- [ ] **Step 3: 创建 config.py**

```python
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
}


def ensure_dirs():
    for d in [UPLOAD_DIR, AUDIO_DIR, RESULT_DIR]:
        os.makedirs(d, exist_ok=True)
```

- [ ] **Step 4: 创建目录并验证**

Run: `cd D:/4-MyProject/video_txt && python -c "from config import ensure_dirs, BASE_DIR; ensure_dirs(); print(f'Base: {BASE_DIR}')"`
Expected: 输出 Base 路径，无报错

- [ ] **Step 5: Commit**

```bash
git init
git add pyproject.toml config.py
git commit -m "feat: project init with uv config and app settings"
```

---

### Task 2: 数据库模块

**Files:**
- Create: `database.py`
- Create: `tests/test_database.py`

- [ ] **Step 1: 写数据库模块的失败测试**

```python
# tests/test_database.py
import os
import pytest
from database import Database

TEST_DB = "test_video_txt.db"


@pytest.fixture
def db():
    d = Database(TEST_DB)
    d.init_db()
    yield d
    d.close()
    if os.path.exists(TEST_DB):
        os.remove(TEST_DB)


def test_init_db_creates_tables(db):
    tables = db.execute(
        "SELECT name FROM sqlite_master WHERE type='table'"
    ).fetchall()
    names = [t[0] for t in tables]
    assert "tasks" in names
    assert "settings" in names


def test_create_task(db):
    task_id = db.create_task("test.mp4", "/videos/test.mp4")
    assert task_id is not None
    task = db.get_task(task_id)
    assert task["filename"] == "test.mp4"
    assert task["status"] == "pending"
    assert task["progress"] == 0


def test_update_task_progress(db):
    task_id = db.create_task("test.mp4", "/videos/test.mp4")
    db.update_task(task_id, status="processing", progress=50)
    task = db.get_task(task_id)
    assert task["status"] == "processing"
    assert task["progress"] == 50


def test_delete_task(db):
    task_id = db.create_task("test.mp4", "/videos/test.mp4")
    db.delete_task(task_id)
    task = db.get_task(task_id)
    assert task is None


def test_get_all_tasks(db):
    db.create_task("a.mp4", "/videos/a.mp4")
    db.create_task("b.mp4", "/videos/b.mp4")
    tasks = db.get_all_tasks()
    assert len(tasks) == 2


def test_settings(db):
    db.set_setting("whisper_model", "base")
    value = db.get_setting("whisper_model")
    assert value == "base"


def test_get_setting_default(db):
    value = db.get_setting("nonexistent", "tiny")
    assert value == "tiny"
```

- [ ] **Step 2: 运行测试确认失败**

Run: `cd D:/4-MyProject/video_txt && uv run pytest tests/test_database.py -v`
Expected: FAIL — `ModuleNotFoundError: No module named 'database'`

- [ ] **Step 3: 实现数据库模块**

```python
# database.py
import sqlite3
from datetime import datetime


class Database:
    def __init__(self, db_path: str):
        self.db_path = db_path
        self._conn = None

    @property
    def conn(self):
        if self._conn is None:
            self._conn = sqlite3.connect(self.db_path)
            self._conn.row_factory = sqlite3.Row
        return self._conn

    def init_db(self):
        self.conn.executescript("""
            CREATE TABLE IF NOT EXISTS tasks (
                id TEXT PRIMARY KEY,
                filename TEXT NOT NULL,
                video_path TEXT,
                result_path TEXT,
                source_lang TEXT,
                status TEXT DEFAULT 'pending',
                progress INTEGER DEFAULT 0,
                stage TEXT DEFAULT '',
                current_segment TEXT DEFAULT '',
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                completed_at TIMESTAMP
            );
            CREATE TABLE IF NOT EXISTS settings (
                key TEXT PRIMARY KEY,
                value TEXT
            );
        """)
        self.conn.commit()

    def create_task(self, filename: str, video_path: str) -> str:
        import uuid
        task_id = uuid.uuid4().hex[:8]
        self.conn.execute(
            "INSERT INTO tasks (id, filename, video_path) VALUES (?, ?, ?)",
            (task_id, filename, video_path),
        )
        self.conn.commit()
        return task_id

    def get_task(self, task_id: str) -> dict | None:
        row = self.conn.execute(
            "SELECT * FROM tasks WHERE id = ?", (task_id,)
        ).fetchone()
        return dict(row) if row else None

    def update_task(self, task_id: str, **kwargs):
        if not kwargs:
            return
        sets = ", ".join(f"{k} = ?" for k in kwargs)
        values = list(kwargs.values()) + [task_id]
        self.conn.execute(
            f"UPDATE tasks SET {sets} WHERE id = ?", values
        )
        self.conn.commit()

    def delete_task(self, task_id: str):
        self.conn.execute("DELETE FROM tasks WHERE id = ?", (task_id,))
        self.conn.commit()

    def get_all_tasks(self) -> list[dict]:
        rows = self.conn.execute(
            "SELECT * FROM tasks ORDER BY created_at DESC"
        ).fetchall()
        return [dict(r) for r in rows]

    def set_setting(self, key: str, value: str):
        self.conn.execute(
            "INSERT OR REPLACE INTO settings (key, value) VALUES (?, ?)",
            (key, value),
        )
        self.conn.commit()

    def get_setting(self, key: str, default: str = "") -> str:
        row = self.conn.execute(
            "SELECT value FROM settings WHERE key = ?", (key,)
        ).fetchone()
        return row["value"] if row else default

    def execute(self, sql: str, params=()):
        return self.conn.execute(sql, params)

    def close(self):
        if self._conn:
            self._conn.close()
            self._conn = None
```

- [ ] **Step 4: 运行测试确认通过**

Run: `cd D:/4-MyProject/video_txt && uv run pytest tests/test_database.py -v`
Expected: 全部 PASS

- [ ] **Step 5: Commit**

```bash
git add database.py tests/test_database.py
git commit -m "feat: add database module with task and settings CRUD"
```

---

### Task 3: 音频提取模块

**Files:**
- Create: `audio_extractor.py`
- Create: `tests/test_audio_extractor.py`

- [ ] **Step 1: 写音频提取的失败测试**

```python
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
```

- [ ] **Step 2: 运行测试确认失败**

Run: `cd D:/4-MyProject/video_txt && uv run pytest tests/test_audio_extractor.py -v`
Expected: FAIL — `ModuleNotFoundError`

- [ ] **Step 3: 实现音频提取模块**

```python
# audio_extractor.py
import os
import subprocess


def extract_audio(video_path: str, output_dir: str) -> str:
    """使用 ffmpeg 提取音频为 16kHz 单声道 WAV 格式"""
    if not os.path.exists(video_path):
        raise FileNotFoundError(f"视频文件不存在: {video_path}")

    basename = os.path.splitext(os.path.basename(video_path))[0]
    output_path = os.path.join(output_dir, f"{basename}.wav")

    cmd = [
        "ffmpeg",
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
```

- [ ] **Step 4: 运行测试确认通过**

Run: `cd D:/4-MyProject/video_txt && uv run pytest tests/test_audio_extractor.py -v`
Expected: 全部 PASS

- [ ] **Step 5: Commit**

```bash
git add audio_extractor.py tests/test_audio_extractor.py
git commit -m "feat: add audio extraction module with ffmpeg"
```

---

### Task 4: 语音识别模块

**Files:**
- Create: `transcriber.py`
- Create: `tests/test_transcriber.py`

- [ ] **Step 1: 写语音识别的失败测试**

```python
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
```

- [ ] **Step 2: 运行测试确认失败**

Run: `cd D:/4-MyProject/video_txt && uv run pytest tests/test_transcriber.py -v`
Expected: FAIL — `ModuleNotFoundError`

- [ ] **Step 3: 实现语音识别模块**

```python
# transcriber.py
import os
import whisper


def transcribe_audio(audio_path: str, model_size: str = "tiny") -> dict:
    """使用 Whisper 识别语音，返回文本和分段信息"""
    if not os.path.exists(audio_path):
        raise FileNotFoundError(f"音频文件不存在: {audio_path}")

    model = whisper.load_model(model_size)
    result = model.transcribe(audio_path)

    return {
        "text": result["text"].strip(),
        "segments": [
            {
                "start": seg["start"],
                "end": seg["end"],
                "text": seg["text"].strip(),
            }
            for seg in result["segments"]
        ],
        "language": result.get("language", "unknown"),
    }
```

- [ ] **Step 4: 运行测试确认通过**

Run: `cd D:/4-MyProject/video_txt && uv run pytest tests/test_transcriber.py -v`
Expected: 全部 PASS

- [ ] **Step 5: Commit**

```bash
git add transcriber.py tests/test_transcriber.py
git commit -m "feat: add Whisper transcription module"
```

---

### Task 5: 翻译模块

**Files:**
- Create: `translator.py`
- Create: `tests/test_translator.py`

- [ ] **Step 1: 写翻译模块的失败测试**

```python
# tests/test_translator.py
import pytest
from unittest.mock import patch
from translator import translate_text, BaiduTranslator


def test_baidu_translator_translate():
    mock_response = MagicMock()
    mock_response.json.return_value = {
        "trans_result": [{"dst": "你好世界"}]
    }
    mock_response.status_code = 200

    with patch("translator.requests.post", return_value=mock_response):
        translator = BaiduTranslator("test_app_id", "test_secret_key")
        result = translator.translate("Hello World", "en")

    assert result == "你好世界"


def test_translate_text_with_chinese_source():
    result = translate_text("你好世界", "zh")
    assert result == "你好世界"


def test_translate_text_with_english_source():
    mock_response = MagicMock()
    mock_response.json.return_value = {
        "trans_result": [{"dst": "你好"}]
    }
    mock_response.status_code = 200

    with patch("translator.requests.post", return_value=mock_response):
        result = translate_text("Hello", "en", app_id="id", secret_key="key")

    assert result == "你好"


def test_translate_text_no_credentials():
    with pytest.raises(ValueError, match="缺少翻译 API"):
        translate_text("Hello", "en")


def test_baidu_translator_api_error():
    mock_response = MagicMock()
    mock_response.json.return_value = {"error_code": "54001", "error_msg": "Invalid Sign"}
    mock_response.status_code = 200

    with patch("translator.requests.post", return_value=mock_response):
        translator = BaiduTranslator("bad_id", "bad_key")
        with pytest.raises(RuntimeError, match="翻译失败"):
            translator.translate("Hello", "en")
```

- [ ] **Step 2: 运行测试确认失败**

Run: `cd D:/4-MyProject/video_txt && uv run pytest tests/test_translator.py -v`
Expected: FAIL — `ModuleNotFoundError`

- [ ] **Step 3: 实现翻译模块**

```python
# translator.py
import hashlib
import random
import requests


class BaiduTranslator:
    def __init__(self, app_id: str, secret_key: str):
        self.app_id = app_id
        self.secret_key = secret_key
        self.api_url = "https://fanyi-api.baidu.com/api/trans/vip/translate"

    def translate(self, text: str, source_lang: str) -> str:
        salt = str(random.randint(32768, 65536))
        sign_str = f"{self.app_id}{text}{salt}{self.secret_key}"
        sign = hashlib.md5(sign_str.encode()).hexdigest()

        lang_map = {
            "en": "en", "ja": "jp", "ko": "kor",
            "fr": "fra", "de": "de", "es": "spa",
            "ru": "ru", "pt": "pt", "it": "it",
        }
        from_lang = lang_map.get(source_lang, source_lang)

        params = {
            "q": text,
            "from": from_lang,
            "to": "zh",
            "appid": self.app_id,
            "salt": salt,
            "sign": sign,
        }

        resp = requests.post(self.api_url, data=params)
        result = resp.json()

        if "error_code" in result:
            raise RuntimeError(f"翻译失败: {result.get('error_msg', result['error_code'])}")

        return "\n".join(r["dst"] for r in result["trans_result"])


def translate_text(
    text: str,
    source_lang: str,
    app_id: str = "",
    secret_key: str = "",
) -> str:
    """翻译文本到中文。中文源文本直接返回，其他语言调用翻译 API。"""
    if source_lang == "zh":
        return text

    if not app_id or not secret_key:
        raise ValueError("缺少翻译 API 配置（app_id 或 secret_key）")

    translator = BaiduTranslator(app_id, secret_key)
    return translator.translate(text, source_lang)
```

- [ ] **Step 4: 运行测试确认通过**

Run: `cd D:/4-MyProject/video_txt && uv run pytest tests/test_translator.py -v`
Expected: 全部 PASS

- [ ] **Step 5: Commit**

```bash
git add translator.py tests/test_translator.py
git commit -m "feat: add Baidu translation module"
```

---

### Task 6: Markdown 生成模块

**Files:**
- Create: `markdown_generator.py`
- Create: `tests/test_markdown_generator.py`

- [ ] **Step 1: 写 Markdown 生成的失败测试**

```python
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
```

- [ ] **Step 2: 运行测试确认失败**

Run: `cd D:/4-MyProject/video_txt && uv run pytest tests/test_markdown_generator.py -v`
Expected: FAIL — `ModuleNotFoundError`

- [ ] **Step 3: 实现 Markdown 生成模块**

```python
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
```

- [ ] **Step 4: 运行测试确认通过**

Run: `cd D:/4-MyProject/video_txt && uv run pytest tests/test_markdown_generator.py -v`
Expected: 全部 PASS

- [ ] **Step 5: Commit**

```bash
git add markdown_generator.py tests/test_markdown_generator.py
git commit -m "feat: add Markdown generation module with timestamps"
```

---

### Task 7: 处理流程编排模块

**Files:**
- Create: `processor.py`
- Create: `tests/test_processor.py`

- [ ] **Step 1: 写处理流程的失败测试**

```python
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

        processor.process_task(task_id, whisper_model="tiny", language_preference="chinese_and_translate")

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
```

- [ ] **Step 2: 运行测试确认失败**

Run: `cd D:/4-MyProject/video_txt && uv run pytest tests/test_processor.py -v`
Expected: FAIL — `ModuleNotFoundError`

- [ ] **Step 3: 实现处理流程编排模块**

```python
# processor.py
import os
import threading
from audio_extractor import extract_audio
from transcriber import transcribe_audio
from translator import translate_text
from markdown_generator import generate_markdown


class VideoProcessor:
    def __init__(self, db, upload_dir: str, audio_dir: str, result_dir: str):
        self.db = db
        self.upload_dir = upload_dir
        self.audio_dir = audio_dir
        self.result_dir = result_dir

    def create_task(self, filename: str) -> str:
        video_path = os.path.join(self.upload_dir, filename)
        return self.db.create_task(filename, video_path)

    def process_task(
        self,
        task_id: str,
        whisper_model: str = "tiny",
        language_preference: str = "chinese_only",
        baidu_app_id: str = "",
        baidu_secret_key: str = "",
    ):
        try:
            self._do_process(
                task_id, whisper_model, language_preference,
                baidu_app_id, baidu_secret_key,
            )
        except Exception as e:
            self.db.update_task(task_id, status="failed", stage=str(e))

    def _do_process(
        self,
        task_id: str,
        whisper_model: str,
        language_preference: str,
        baidu_app_id: str,
        baidu_secret_key: str,
    ):
        task = self.db.get_task(task_id)
        video_path = task["video_path"]

        # Step 1: 提取音频
        self.db.update_task(task_id, status="processing", progress=10, stage="extracting_audio")
        audio_path = extract_audio(video_path, self.audio_dir)

        # Step 2: 语音识别
        self.db.update_task(task_id, progress=30, stage="speech_recognition")
        result = transcribe_audio(audio_path, model_size=whisper_model)

        segments = result["segments"]
        source_lang = result["language"]
        need_translate = (
            source_lang != "zh"
            and language_preference == "chinese_and_translate"
            and baidu_app_id
            and baidu_secret_key
        )

        # Step 3: 翻译（如果需要）
        translated = False
        if need_translate:
            self.db.update_task(task_id, progress=60, stage="translating")
            for seg in segments:
                seg["translation"] = translate_text(
                    seg["text"], source_lang,
                    app_id=baidu_app_id, secret_key=baidu_secret_key,
                )
            translated = True

        # Step 4: 生成 Markdown
        self.db.update_task(task_id, progress=80, stage="generating_markdown")
        metadata = {
            "filename": task["filename"],
            "language": source_lang,
            "model": whisper_model,
            "translated": translated,
        }
        md_content = generate_markdown(segments, metadata)

        # 保存结果
        result_filename = f"{os.path.splitext(task['filename'])[0]}.md"
        result_path = os.path.join(self.result_dir, result_filename)
        with open(result_path, "w", encoding="utf-8") as f:
            f.write(md_content)

        self.db.update_task(
            task_id,
            status="completed",
            progress=100,
            result_path=result_path,
            source_lang=source_lang,
            stage="done",
        )

        # 清理临时音频
        if os.path.exists(audio_path):
            os.remove(audio_path)

    def start_async(self, task_id: str, **kwargs):
        """在后台线程中启动处理"""
        thread = threading.Thread(
            target=self.process_task,
            args=(task_id,),
            kwargs=kwargs,
        )
        thread.daemon = True
        thread.start()
```

- [ ] **Step 4: 运行测试确认通过**

Run: `cd D:/4-MyProject/video_txt && uv run pytest tests/test_processor.py -v`
Expected: 全部 PASS

- [ ] **Step 5: Commit**

```bash
git add processor.py tests/test_processor.py
git commit -m "feat: add video processor orchestrator with async support"
```

---

### Task 8: Flask API

**Files:**
- Create: `app.py`
- Create: `tests/test_api.py`

- [ ] **Step 1: 写 Flask API 的失败测试**

```python
# tests/test_api.py
import os
import json
import pytest
from unittest.mock import patch, MagicMock
from app import create_app


@pytest.fixture
def client(tmp_path):
    upload_dir = str(tmp_path / "videos")
    audio_dir = str(tmp_path / "audio")
    result_dir = str(tmp_path / "results")
    db_path = str(tmp_path / "test.db")
    os.makedirs(upload_dir, exist_ok=True)
    os.makedirs(audio_dir, exist_ok=True)
    os.makedirs(result_dir, exist_ok=True)

    app = create_app(
        db_path=db_path,
        upload_dir=upload_dir,
        audio_dir=audio_dir,
        result_dir=result_dir,
    )
    app.config["TESTING"] = True
    with app.test_client() as c:
        yield c


def test_upload_file(client, tmp_path):
    # 创建一个假视频文件用于上传
    fake_video = tmp_path / "test.mp4"
    fake_video.write_bytes(b"\x00" * 100)

    with open(str(fake_video), "rb") as f:
        resp = client.post(
            "/upload",
            data={"file": (f, "test.mp4")},
            content_type="multipart/form-data",
        )

    assert resp.status_code == 200
    data = resp.get_json()
    assert "task_id" in data
    assert data["filename"] == "test.mp4"


def test_upload_no_file(client):
    resp = client.post("/upload", content_type="multipart/form-data")
    assert resp.status_code == 400


def test_progress(client, tmp_path):
    fake_video = tmp_path / "test.mp4"
    fake_video.write_bytes(b"\x00" * 100)

    with open(str(fake_video), "rb") as f:
        resp = client.post(
            "/upload",
            data={"file": (f, "test.mp4")},
            content_type="multipart/form-data",
        )
    task_id = resp.get_json()["task_id"]

    resp = client.get(f"/progress/{task_id}")
    assert resp.status_code == 200
    data = resp.get_json()
    assert data["task_id"] == task_id
    assert "status" in data
    assert "progress" in data


def test_progress_nonexistent_task(client):
    resp = client.get("/progress/nonexistent")
    assert resp.status_code == 404


def test_history_empty(client):
    resp = client.get("/history")
    assert resp.status_code == 200
    assert resp.get_json() == []


def test_history_after_upload(client, tmp_path):
    fake_video = tmp_path / "test.mp4"
    fake_video.write_bytes(b"\x00" * 100)

    with open(str(fake_video), "rb") as f:
        client.post(
            "/upload",
            data={"file": (f, "test.mp4")},
            content_type="multipart/form-data",
        )

    resp = client.get("/history")
    data = resp.get_json()
    assert len(data) >= 1
    assert data[0]["filename"] == "test.mp4"


def test_delete_task(client, tmp_path):
    fake_video = tmp_path / "test.mp4"
    fake_video.write_bytes(b"\x00" * 100)

    with open(str(fake_video), "rb") as f:
        resp = client.post(
            "/upload",
            data={"file": (f, "test.mp4")},
            content_type="multipart/form-data",
        )
    task_id = resp.get_json()["task_id"]

    resp = client.delete(f"/delete/{task_id}")
    assert resp.status_code == 200

    resp = client.get(f"/progress/{task_id}")
    assert resp.status_code == 404


def test_settings_get_default(client):
    resp = client.get("/settings")
    assert resp.status_code == 200
    data = resp.get_json()
    assert "whisper_model" in data


def test_settings_update(client):
    resp = client.post("/settings", json={"whisper_model": "base"})
    assert resp.status_code == 200

    resp = client.get("/settings")
    assert resp.get_json()["whisper_model"] == "base"
```

- [ ] **Step 2: 运行测试确认失败**

Run: `cd D:/4-MyProject/video_txt && uv run pytest tests/test_api.py -v`
Expected: FAIL — `ModuleNotFoundError`

- [ ] **Step 3: 实现 Flask 主程序**

```python
# app.py
import os
from flask import Flask, request, jsonify, send_file
from werkzeug.utils import secure_filename
from database import Database
from processor import VideoProcessor
from config import ALLOWED_EXTENSIONS, DEFAULT_SETTINGS


def create_app(
    db_path: str = None,
    upload_dir: str = None,
    audio_dir: str = None,
    result_dir: str = None,
):
    app = Flask(__name__)

    if db_path is None:
        from config import DB_PATH, UPLOAD_DIR, AUDIO_DIR, RESULT_DIR
        db_path = DB_PATH
        upload_dir = UPLOAD_DIR
        audio_dir = AUDIO_DIR
        result_dir = RESULT_DIR

    app.config["MAX_CONTENT_LENGTH"] = 2 * 1024 * 1024 * 1024

    db = Database(db_path)
    db.init_db()

    # 初始化默认设置
    for key, value in DEFAULT_SETTINGS.items():
        if not db.get_setting(key):
            db.set_setting(key, str(value))

    processor = VideoProcessor(db, upload_dir, audio_dir, result_dir)

    def _get_settings_dict():
        return {k: db.get_setting(k, str(DEFAULT_SETTINGS.get(k, "")))
                for k in DEFAULT_SETTINGS}

    @app.route("/upload", methods=["POST"])
    def upload():
        if "file" not in request.files:
            return jsonify({"error": "未找到上传文件"}), 400

        file = request.files["file"]
        if file.filename == "":
            return jsonify({"error": "文件名为空"}), 400

        ext = file.filename.rsplit(".", 1)[-1].lower()
        if ext not in ALLOWED_EXTENSIONS:
            return jsonify({"error": f"不支持的格式: {ext}"}), 400

        filename = secure_filename(file.filename)
        filepath = os.path.join(upload_dir, filename)
        file.save(filepath)

        task_id = processor.create_task(filename)

        # 自动开始处理
        settings = _get_settings_dict()
        processor.start_async(
            task_id,
            whisper_model=settings.get("whisper_model", "tiny"),
            language_preference=settings.get("language_preference", "chinese_only"),
            baidu_app_id=settings.get("baidu_app_id", ""),
            baidu_secret_key=settings.get("baidu_secret_key", ""),
        )

        return jsonify({"task_id": task_id, "filename": filename})

    @app.route("/progress/<task_id>")
    def progress(task_id):
        task = db.get_task(task_id)
        if not task:
            return jsonify({"error": "任务不存在"}), 404
        return jsonify({
            "task_id": task["id"],
            "status": task["status"],
            "progress": task["progress"],
            "stage": task["stage"],
            "current_segment": task.get("current_segment", ""),
        })

    @app.route("/history")
    def history():
        tasks = db.get_all_tasks()
        return jsonify(tasks)

    @app.route("/download/<task_id>")
    def download(task_id):
        task = db.get_task(task_id)
        if not task or not task["result_path"]:
            return jsonify({"error": "结果不存在"}), 404
        if not os.path.exists(task["result_path"]):
            return jsonify({"error": "文件已丢失"}), 404
        return send_file(task["result_path"], as_attachment=True)

    @app.route("/delete/<task_id>", methods=["DELETE"])
    def delete(task_id):
        task = db.get_task(task_id)
        if not task:
            return jsonify({"error": "任务不存在"}), 404
        # 删除结果文件
        if task["result_path"] and os.path.exists(task["result_path"]):
            os.remove(task["result_path"])
        if task["video_path"] and os.path.exists(task["video_path"]):
            os.remove(task["video_path"])
        db.delete_task(task_id)
        return jsonify({"message": "已删除"})

    @app.route("/settings", methods=["GET"])
    def get_settings():
        return jsonify(_get_settings_dict())

    @app.route("/settings", methods=["POST"])
    def update_settings():
        data = request.get_json()
        if not data:
            return jsonify({"error": "无效数据"}), 400
        for key, value in data.items():
            db.set_setting(key, str(value))
        return jsonify({"message": "设置已更新"})

    return app


if __name__ == "__main__":
    from config import ensure_dirs
    ensure_dirs()
    app = create_app()
    app.run(debug=True, port=5000)
```

- [ ] **Step 4: 运行测试确认通过**

Run: `cd D:/4-MyProject/video_txt && uv run pytest tests/test_api.py -v`
Expected: 全部 PASS

- [ ] **Step 5: Commit**

```bash
git add app.py tests/test_api.py
git commit -m "feat: add Flask API with upload, progress, history, settings"
```

---

### Task 9: 前端 - HTML 模板与基础布局

**Files:**
- Create: `templates/index.html`
- Create: `static/css/style.css`

- [ ] **Step 1: 创建 CSS 样式文件**

```css
/* static/css/style.css */
:root {
  --primary: #0D9488;
  --primary-light: #14B8A6;
  --primary-bg: #F0FDFA;
  --accent: #EA580C;
  --accent-light: #FB923C;
  --bg: #F0FDFA;
  --white: #FFFFFF;
  --gray-50: #F9FAFB;
  --gray-100: #F3F4F6;
  --gray-200: #E5E7EB;
  --gray-300: #D1D5DB;
  --gray-500: #6B7280;
  --gray-700: #374151;
  --gray-900: #111827;
  --shadow: 0 1px 3px rgba(0,0,0,0.1);
  --shadow-md: 0 4px 6px rgba(0,0,0,0.07);
  --radius: 12px;
  --transition: all 0.2s ease;
}

* { margin: 0; padding: 0; box-sizing: border-box; }

body {
  font-family: 'Plus Jakarta Sans', -apple-system, BlinkMacSystemFont, sans-serif;
  background: var(--bg);
  color: var(--gray-900);
  display: flex;
  min-height: 100vh;
}

/* 侧边栏 */
.sidebar {
  width: 200px;
  background: var(--white);
  border-right: 1px solid var(--gray-200);
  padding: 24px 16px;
  display: flex;
  flex-direction: column;
  position: fixed;
  height: 100vh;
}

.sidebar-logo {
  font-size: 20px;
  font-weight: 700;
  color: var(--primary);
  padding: 0 12px 24px;
  border-bottom: 1px solid var(--gray-200);
  margin-bottom: 16px;
}

.sidebar-nav {
  display: flex;
  flex-direction: column;
  gap: 4px;
}

.nav-item {
  display: flex;
  align-items: center;
  gap: 10px;
  padding: 10px 12px;
  border-radius: 8px;
  cursor: pointer;
  color: var(--gray-700);
  font-size: 14px;
  font-weight: 500;
  transition: var(--transition);
  border: none;
  background: none;
  width: 100%;
  text-align: left;
}

.nav-item:hover { background: var(--gray-100); }
.nav-item.active { background: var(--primary-bg); color: var(--primary); }

/* 主内容区 */
.main-content {
  margin-left: 200px;
  flex: 1;
  padding: 32px;
  max-width: 960px;
}

/* 上传区域 */
.upload-zone {
  border: 2px dashed var(--gray-300);
  border-radius: var(--radius);
  padding: 60px 40px;
  text-align: center;
  background: var(--white);
  transition: var(--transition);
  cursor: pointer;
}

.upload-zone:hover, .upload-zone.dragover {
  border-color: var(--primary);
  background: var(--primary-bg);
}

.upload-zone h3 {
  font-size: 18px;
  color: var(--gray-700);
  margin-bottom: 8px;
}

.upload-zone p {
  color: var(--gray-500);
  font-size: 14px;
}

/* 进度面板 */
.progress-panel {
  background: var(--white);
  border-radius: var(--radius);
  padding: 24px;
  margin-top: 24px;
  box-shadow: var(--shadow);
}

.progress-bar-container {
  width: 100%;
  height: 8px;
  background: var(--gray-200);
  border-radius: 4px;
  overflow: hidden;
  margin: 16px 0;
}

.progress-bar {
  height: 100%;
  background: linear-gradient(90deg, var(--primary), var(--primary-light));
  border-radius: 4px;
  transition: width 0.3s ease;
}

.stage-text {
  font-size: 14px;
  color: var(--gray-500);
  margin-top: 8px;
}

.cancel-btn {
  margin-top: 12px;
  padding: 6px 16px;
  border: 1px solid var(--accent);
  color: var(--accent);
  background: none;
  border-radius: 6px;
  cursor: pointer;
  font-size: 13px;
  transition: var(--transition);
}

.cancel-btn:hover { background: var(--accent); color: var(--white); }

/* 历史列表 */
.history-table {
  width: 100%;
  border-collapse: collapse;
  background: var(--white);
  border-radius: var(--radius);
  overflow: hidden;
  box-shadow: var(--shadow);
}

.history-table th {
  background: var(--gray-50);
  padding: 12px 16px;
  text-align: left;
  font-size: 13px;
  color: var(--gray-500);
  font-weight: 600;
  border-bottom: 1px solid var(--gray-200);
}

.history-table td {
  padding: 12px 16px;
  font-size: 14px;
  border-bottom: 1px solid var(--gray-100);
}

.history-table tr:hover td { background: var(--gray-50); }

.status-badge {
  display: inline-block;
  padding: 2px 10px;
  border-radius: 12px;
  font-size: 12px;
  font-weight: 500;
}

.status-processing { background: #FEF3C7; color: #92400E; }
.status-completed { background: #D1FAE5; color: #065F46; }
.status-failed { background: #FEE2E2; color: #991B1B; }
.status-pending { background: var(--gray-100); color: var(--gray-500); }

.action-btn {
  padding: 4px 10px;
  border: 1px solid var(--gray-300);
  border-radius: 6px;
  background: var(--white);
  cursor: pointer;
  font-size: 12px;
  margin-right: 4px;
  transition: var(--transition);
}

.action-btn:hover { border-color: var(--primary); color: var(--primary); }
.action-btn.danger:hover { border-color: #EF4444; color: #EF4444; }

/* 设置页面 */
.settings-form {
  background: var(--white);
  border-radius: var(--radius);
  padding: 24px;
  box-shadow: var(--shadow);
}

.form-group {
  margin-bottom: 20px;
}

.form-group label {
  display: block;
  font-size: 14px;
  font-weight: 600;
  color: var(--gray-700);
  margin-bottom: 6px;
}

.form-group input, .form-group select {
  width: 100%;
  padding: 8px 12px;
  border: 1px solid var(--gray-300);
  border-radius: 8px;
  font-size: 14px;
  transition: var(--transition);
}

.form-group input:focus, .form-group select:focus {
  outline: none;
  border-color: var(--primary);
  box-shadow: 0 0 0 3px rgba(13, 148, 136, 0.1);
}

.save-btn {
  padding: 10px 24px;
  background: var(--primary);
  color: var(--white);
  border: none;
  border-radius: 8px;
  font-size: 14px;
  font-weight: 600;
  cursor: pointer;
  transition: var(--transition);
}

.save-btn:hover { background: var(--primary-light); }

/* 空状态 */
.empty-state {
  text-align: center;
  padding: 60px 20px;
  color: var(--gray-500);
}

.empty-state p { font-size: 14px; }
```

- [ ] **Step 2: 创建 HTML 模板**

```html
<!-- templates/index.html -->
<!DOCTYPE html>
<html lang="zh-CN">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <title>VideoTXT - 视频转文字</title>
  <link rel="stylesheet" href="/static/css/style.css">
  <link rel="preconnect" href="https://fonts.googleapis.com">
  <link href="https://fonts.googleapis.com/css2?family=Plus+Jakarta+Sans:wght@400;500;600;700&display=swap" rel="stylesheet">
</head>
<body>
  <aside class="sidebar">
    <div class="sidebar-logo">VideoTXT</div>
    <nav class="sidebar-nav">
      <button class="nav-item" :class="{ active: currentView === 'upload' }" @click="currentView = 'upload'">
        <span>&#128249;</span> 上传
      </button>
      <button class="nav-item" :class="{ active: currentView === 'history' }" @click="loadHistory(); currentView = 'history'">
        <span>&#128203;</span> 历史
      </button>
      <button class="nav-item" :class="{ active: currentView === 'settings' }" @click="loadSettings(); currentView = 'settings'">
        <span>&#9881;</span> 设置
      </button>
    </nav>
  </aside>

  <main class="main-content">
    <!-- 上传视图 -->
    <div v-if="currentView === 'upload'">
      <div class="upload-zone"
           :class="{ dragover: isDragging }"
           @dragover.prevent="isDragging = true"
           @dragleave="isDragging = false"
           @drop.prevent="handleDrop"
           @click="$refs.fileInput.click()">
        <h3>拖拽视频文件到此处</h3>
        <p>支持 MP4, AVI, MKV, MOV, WebM 格式</p>
        <input type="file" ref="fileInput" :accept="allowedFormats" @change="handleFileSelect" style="display:none">
      </div>

      <!-- 进度面板 -->
      <div v-if="currentTask" class="progress-panel">
        <h3 style="font-size:16px; margin-bottom:8px;">{{ currentTask.filename }}</h3>
        <div class="progress-bar-container">
          <div class="progress-bar" :style="{ width: currentTask.progress + '%' }"></div>
        </div>
        <div style="display:flex; justify-content:space-between; align-items:center;">
          <span class="stage-text">{{ stageLabel(currentTask.stage) }} ({{ currentTask.progress }}%)</span>
          <button v-if="currentTask.status === 'processing'" class="cancel-btn" @click="cancelTask">取消</button>
        </div>
      </div>
    </div>

    <!-- 历史视图 -->
    <div v-if="currentView === 'history'">
      <h2 style="font-size:20px; margin-bottom:20px;">历史记录</h2>
      <div v-if="tasks.length === 0" class="empty-state">
        <p>暂无处理记录</p>
      </div>
      <table v-else class="history-table">
        <thead>
          <tr>
            <th>文件名</th>
            <th>语言</th>
            <th>状态</th>
            <th>时间</th>
            <th>操作</th>
          </tr>
        </thead>
        <tbody>
          <tr v-for="task in tasks" :key="task.id">
            <td>{{ task.filename }}</td>
            <td>{{ task.source_lang || '-' }}</td>
            <td>
              <span class="status-badge" :class="'status-' + task.status">
                {{ statusLabel(task.status) }}
              </span>
            </td>
            <td>{{ formatTime(task.created_at) }}</td>
            <td>
              <button v-if="task.status === 'completed'" class="action-btn" @click="viewResult(task)">查看</button>
              <button v-if="task.status === 'completed'" class="action-btn" @click="downloadResult(task)">下载</button>
              <button class="action-btn danger" @click="deleteTask(task.id)">删除</button>
            </td>
          </tr>
        </tbody>
      </table>
    </div>

    <!-- 设置视图 -->
    <div v-if="currentView === 'settings'">
      <h2 style="font-size:20px; margin-bottom:20px;">设置</h2>
      <div class="settings-form">
        <div class="form-group">
          <label>Whisper 模型</label>
          <select v-model="settings.whisper_model">
            <option value="tiny">tiny (39MB, 最快)</option>
            <option value="base">base (74MB, 推荐)</option>
            <option value="small">small (244MB, 较准)</option>
          </select>
        </div>
        <div class="form-group">
          <label>语言偏好</label>
          <select v-model="settings.language_preference">
            <option value="chinese_only">仅中文（不翻译）</option>
            <option value="chinese_and_translate">中文 + 外语翻译</option>
          </select>
        </div>
        <div class="form-group">
          <label>百度翻译 App ID</label>
          <input type="text" v-model="settings.baidu_app_id" placeholder="输入百度翻译 App ID">
        </div>
        <div class="form-group">
          <label>百度翻译 Secret Key</label>
          <input type="password" v-model="settings.baidu_secret_key" placeholder="输入百度翻译 Secret Key">
        </div>
        <button class="save-btn" @click="saveSettings">保存设置</button>
        <span v-if="settingsSaved" style="color:var(--primary); margin-left:12px; font-size:14px;">已保存</span>
      </div>
    </div>
  </main>

  <script src="https://unpkg.com/vue@3/dist/vue.global.prod.js"></script>
  <script src="/static/js/app.js"></script>
</body>
</html>
```

- [ ] **Step 3: 在 app.py 中添加首页路由**

在 `app.py` 的 `create_app` 函数中，`@app.route("/upload")` 之前添加:

```python
    from flask import render_template

    @app.route("/")
    def index():
        return render_template("index.html")
```

- [ ] **Step 4: 手动验证页面可访问**

Run: `cd D:/4-MyProject/video_txt && uv run python -c "from app import create_app; app = create_app(db_path=':memory:'); print('App created OK')"`
Expected: 输出 "App created OK"，无报错

- [ ] **Step 5: Commit**

```bash
git add templates/index.html static/css/style.css app.py
git commit -m "feat: add HTML template and CSS with sidebar layout"
```

---

### Task 10: 前端 - Vue 应用

**Files:**
- Create: `static/js/app.js`

- [ ] **Step 1: 创建 Vue 3 应用**

```javascript
// static/js/app.js
const { createApp, ref, reactive, onMounted, onUnmounted } = Vue;

createApp({
  setup() {
    const currentView = ref('upload');
    const isDragging = ref(false);
    const currentTask = ref(null);
    const tasks = ref([]);
    const settings = reactive({
      whisper_model: 'tiny',
      language_preference: 'chinese_only',
      baidu_app_id: '',
      baidu_secret_key: '',
    });
    const settingsSaved = ref(false);
    const allowedFormats = '.mp4,.avi,.mkv,.mov,.webm';
    let pollTimer = null;

    const stageLabels = {
      extracting_audio: '提取音频中...',
      speech_recognition: '识别语音中...',
      translating: '翻译文字中...',
      generating_markdown: '生成文档中...',
      done: '处理完成',
      '': '准备中...',
    };

    const statusLabels = {
      pending: '等待中',
      processing: '处理中',
      completed: '已完成',
      failed: '失败',
    };

    function stageLabel(stage) {
      return stageLabels[stage] || stage;
    }

    function statusLabel(status) {
      return statusLabels[status] || status;
    }

    function formatTime(ts) {
      if (!ts) return '-';
      return new Date(ts).toLocaleString('zh-CN');
    }

    async function handleFileSelect(e) {
      const file = e.target.files[0];
      if (file) await uploadFile(file);
    }

    async function handleDrop(e) {
      isDragging.value = false;
      const file = e.dataTransfer.files[0];
      if (file) await uploadFile(file);
    }

    async function uploadFile(file) {
      const formData = new FormData();
      formData.append('file', file);

      try {
        const resp = await fetch('/upload', { method: 'POST', body: formData });
        const data = await resp.json();
        if (resp.ok) {
          currentTask.value = { id: data.task_id, filename: data.filename, progress: 0, stage: '', status: 'processing' };
          startPolling(data.task_id);
        } else {
          alert(data.error || '上传失败');
        }
      } catch (err) {
        alert('上传出错: ' + err.message);
      }
    }

    function startPolling(taskId) {
      stopPolling();
      pollTimer = setInterval(async () => {
        try {
          const resp = await fetch(`/progress/${taskId}`);
          if (!resp.ok) { stopPolling(); return; }
          const data = await resp.json();
          currentTask.value = { ...currentTask.value, ...data };
          if (data.status === 'completed' || data.status === 'failed') {
            stopPolling();
          }
        } catch {
          stopPolling();
        }
      }, 2000);
    }

    function stopPolling() {
      if (pollTimer) { clearInterval(pollTimer); pollTimer = null; }
    }

    function cancelTask() {
      stopPolling();
      currentTask.value = null;
    }

    async function loadHistory() {
      try {
        const resp = await fetch('/history');
        tasks.value = await resp.json();
      } catch (err) {
        console.error('加载历史失败:', err);
      }
    }

    async function downloadResult(task) {
      window.open(`/download/${task.id}`, '_blank');
    }

    function viewResult(task) {
      window.open(`/download/${task.id}`, '_blank');
    }

    async function deleteTask(taskId) {
      if (!confirm('确定删除此记录？')) return;
      try {
        await fetch(`/delete/${taskId}`, { method: 'DELETE' });
        tasks.value = tasks.value.filter(t => t.id !== taskId);
      } catch (err) {
        alert('删除失败: ' + err.message);
      }
    }

    async function loadSettings() {
      try {
        const resp = await fetch('/settings');
        const data = await resp.json();
        Object.assign(settings, data);
      } catch (err) {
        console.error('加载设置失败:', err);
      }
    }

    async function saveSettings() {
      try {
        const resp = await fetch('/settings', {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify(settings),
        });
        if (resp.ok) {
          settingsSaved.value = true;
          setTimeout(() => { settingsSaved.value = false; }, 2000);
        }
      } catch (err) {
        alert('保存失败: ' + err.message);
      }
    }

    onUnmounted(() => { stopPolling(); });

    return {
      currentView, isDragging, currentTask, tasks, settings,
      settingsSaved, allowedFormats,
      stageLabel, statusLabel, formatTime,
      handleFileSelect, handleDrop, cancelTask,
      loadHistory, downloadResult, viewResult, deleteTask,
      loadSettings, saveSettings,
    };
  },
}).mount('body');
```

- [ ] **Step 2: 启动应用进行手动验证**

Run: `cd D:/4-MyProject/video_txt && uv run python app.py`
Expected: Flask 开发服务器启动，访问 http://localhost:5000 可看到侧边栏布局和上传区域

- [ ] **Step 3: Commit**

```bash
git add static/js/app.js
git commit -m "feat: add Vue 3 frontend with upload, progress, history, settings"
```

---

### Task 11: 集成验证与修复

**Files:**
- Modify: `app.py` — 添加 `render_template` 导入和首页路由
- Modify: `tests/conftest.py` — 添加共享 fixtures

- [ ] **Step 1: 创建测试 conftest.py**

```python
# tests/conftest.py
import os
import pytest
from app import create_app


@pytest.fixture
def app_client(tmp_path):
    upload_dir = str(tmp_path / "videos")
    audio_dir = str(tmp_path / "audio")
    result_dir = str(tmp_path / "results")
    db_path = str(tmp_path / "test.db")
    os.makedirs(upload_dir, exist_ok=True)
    os.makedirs(audio_dir, exist_ok=True)
    os.makedirs(result_dir, exist_ok=True)

    app = create_app(
        db_path=db_path,
        upload_dir=upload_dir,
        audio_dir=audio_dir,
        result_dir=result_dir,
    )
    app.config["TESTING"] = True
    with app.test_client() as c:
        yield c
```

- [ ] **Step 2: 运行所有测试**

Run: `cd D:/4-MyProject/video_txt && uv run pytest tests/ -v`
Expected: 全部 PASS

- [ ] **Step 3: 创建 .gitignore**

```
# .gitignore
__pycache__/
*.pyc
*.db
videos/
audio/
results/
.venv/
*.egg-info/
.uv/
```

- [ ] **Step 4: Commit**

```bash
git add tests/conftest.py .gitignore
git commit -m "feat: add test conftest and gitignore"
```

---

### Task 12: 端到端手动验证

**Files:**
- None (验证步骤)

- [ ] **Step 1: 启动应用**

Run: `cd D:/4-MyProject/video_txt && uv run python app.py`
Expected: 服务器在 http://localhost:5000 吐动

- [ ] **Step 2: 验证上传功能**

打开浏览器访问 http://localhost:5000，拖拽一个小视频文件到上传区域，确认:
- 上传后自动开始处理
- 进度条实时更新
- 处理完成后可查看/下载 Markdown

- [ ] **Step 3: 验证历史页面**

点击侧边栏"历史"，确认:
- 已处理的任务显示在列表中
- 状态标签正确
- 下载和删除功能正常

- [ ] **Step 4: 验证设置页面**

点击侧边栏"设置"，确认:
- 模型选择下拉框可切换
- 翻译 API 配置可填写
- 保存后刷新页面设置保留

- [ ] **Step 5: 最终 Commit**

如果发现问题，修复后提交:
```bash
git add -A
git commit -m "fix: address issues found during e2e testing"
```

如果没有问题:
```bash
git commit --allow-empty -m "chore: e2e verification passed"
```
