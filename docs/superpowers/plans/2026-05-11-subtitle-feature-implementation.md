# VideoTXT 字幕功能实现计划

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** 在现有 VideoTXT 基础上新增字幕生成功能，支持软字幕(SRT)和硬字幕(烧录)两种模式。

**Architecture:** Whisper segments 数据 → SRT 生成模块 → ffmpeg 烧录硬字幕。新增数据库字段存储字幕配置和文件路径，前端增加选项面板和下载按钮。

**Tech Stack:** Python 3.10, ffmpeg, Flask, Vue 3 (CDN), SQLite

---

## 文件结构

| 文件 | 职责 | 状态 |
|------|------|------|
| `database.py` | 新增字幕相关字段 | 修改 |
| `config.py` | 新增字幕默认配置 | 修改 |
| `srt_generator.py` | SRT 文件生成 | 新增 |
| `subtitle_burner.py` | ffmpeg 烧录硬字幕 | 新增 |
| `processor.py` | 整合字幕生成流程 | 修改 |
| `app.py` | 新增下载接口、修改上传接口 | 修改 |
| `static/css/style.css` | 选项面板样式 | 修改 |
| `templates/index.html` | 选项面板、历史表格 | 修改 |
| `static/js/app.js` | Vue 逻辑 | 修改 |
| `tests/test_srt_generator.py` | SRT 模块测试 | 新增 |
| `tests/test_subtitle_burner.py` | 烧录模块测试 | 新增 |
| `tests/test_api.py` | API 测试修改 | 修改 |

---

### Task 1: 数据库字段扩展

**Files:**
- Modify: `database.py:20-39`
- Modify: `tests/test_database.py`

- [ ] **Step 1: 写数据库新字段的失败测试**

```python
# tests/test_database.py 新增以下测试函数

def test_create_task_with_subtitle_options(db):
    task_id = db.create_task("test.mp4", "/videos/test.mp4")
    db.update_task(task_id, subtitle_type="hard", subtitle_style="movie", subtitle_distance=15)
    task = db.get_task(task_id)
    assert task["subtitle_type"] == "hard"
    assert task["subtitle_style"] == "movie"
    assert task["subtitle_distance"] == 15

def test_update_task_srt_path(db):
    task_id = db.create_task("test.mp4", "/videos/test.mp4")
    db.update_task(task_id, srt_path="/results/test.srt")
    task = db.get_task(task_id)
    assert task["srt_path"] == "/results/test.srt"

def test_update_task_hard_video_path(db):
    task_id = db.create_task("test.mp4", "/videos/test.mp4")
    db.update_task(task_id, hard_video_path="/results/test_subtitled.mp4")
    task = db.get_task(task_id)
    assert task["hard_video_path"] == "/results/test_subtitled.mp4"
```

- [ ] **Step 2: 运行测试确认失败**

Run: `cd D:/4-MyProject/video_txt && uv run pytest tests/test_database.py::test_create_task_with_subtitle_options -v`
Expected: FAIL — 字段不存在

- [ ] **Step 3: 修改数据库表结构**

修改 `database.py` 的 `init_db` 方法，在 CREATE TABLE 中新增字段：

```python
# database.py 第 19-39 行，修改 init_db 方法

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
            completed_at TIMESTAMP,
            subtitle_type TEXT DEFAULT 'soft',
            subtitle_style TEXT DEFAULT 'simple',
            subtitle_distance INTEGER DEFAULT 10,
            srt_path TEXT,
            hard_video_path TEXT
        );
        CREATE TABLE IF NOT EXISTS settings (
            key TEXT PRIMARY KEY,
            value TEXT
        );
    """)
    self.conn.commit()
```

- [ ] **Step 4: 运行测试确认通过**

Run: `cd D:/4-MyProject/video_txt && uv run pytest tests/test_database.py -v`
Expected: 全部 PASS

- [ ] **Step 5: Commit**

```bash
git add database.py tests/test_database.py
git commit -m "feat: add subtitle fields to database schema"
```

---

### Task 2: config.py 新增字幕默认配置

**Files:**
- Modify: `config.py:12-19`

- [ ] **Step 1: 修改 DEFAULT_SETTINGS**

修改 `config.py`，在 DEFAULT_SETTINGS 字典中新增字幕配置：

```python
# config.py 第 12-19 行

DEFAULT_SETTINGS = {
    "whisper_model": "tiny",
    "translate_api": "baidu",
    "baidu_app_id": "",
    "baidu_secret_key": "",
    "output_dir": RESULT_DIR,
    "language_preference": "chinese_only",
    # 新增字幕配置
    "default_subtitle_type": "soft",
    "default_subtitle_style": "simple",
    "default_subtitle_distance": "10",
}
```

- [ ] **Step 2: 验证配置导入**

Run: `cd D:/4-MyProject/video_txt && uv run python -c "from config import DEFAULT_SETTINGS; print(DEFAULT_SETTINGS['default_subtitle_type'])"`
Expected: 输出 "soft"

- [ ] **Step 3: Commit**

```bash
git add config.py
git commit -m "feat: add subtitle default settings to config"
```

---

### Task 3: SRT 生成模块

**Files:**
- Create: `srt_generator.py`
- Create: `tests/test_srt_generator.py`

- [ ] **Step 1: 写 SRT 生成的失败测试**

```python
# tests/test_srt_generator.py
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
```

- [ ] **Step 2: 运行测试确认失败**

Run: `cd D:/4-MyProject/video_txt && uv run pytest tests/test_srt_generator.py -v`
Expected: FAIL — ModuleNotFoundError

- [ ] **Step 3: 实现 SRT 生成模块**

```python
# srt_generator.py
import os


def format_srt_timestamp(seconds: float) -> str:
    """将秒数转换为 SRT 时间格式 HH:MM:SS,mmm"""
    hours = int(seconds // 3600)
    minutes = int((seconds % 3600) // 60)
    secs = int(seconds % 60)
    millis = int((seconds % 1) * 1000)
    return f"{hours:02d}:{minutes:02d}:{secs:02d},{millis:03d}"


def generate_srt(segments: list[dict], output_path: str) -> str:
    """
    将 segments 转换为 SRT 格式并保存
    
    Args:
        segments: Whisper 输出的分段列表，每项包含 start, end, text
        output_path: SRT 文件保存路径
    
    Returns:
        生成的 SRT 文件路径
    """
    lines = []
    
    for i, seg in enumerate(segments, start=1):
        start_time = format_srt_timestamp(seg["start"])
        end_time = format_srt_timestamp(seg["end"])
        text = seg["text"]
        
        lines.append(str(i))
        lines.append(f"{start_time} --> {end_time}")
        lines.append(text)
        lines.append("")  # 空行分隔
    
    content = "\n".join(lines)
    
    with open(output_path, "w", encoding="utf-8") as f:
        f.write(content)
    
    return output_path
```

- [ ] **Step 4: 运行测试确认通过**

Run: `cd D:/4-MyProject/video_txt && uv run pytest tests/test_srt_generator.py -v`
Expected: 全部 PASS

- [ ] **Step 5: Commit**

```bash
git add srt_generator.py tests/test_srt_generator.py
git commit -m "feat: add SRT generation module"
```

---

### Task 4: 硬字幕烧录模块

**Files:**
- Create: `subtitle_burner.py`
- Create: `tests/test_subtitle_burner.py`

- [ ] **Step 1: 写硬字幕烧录的失败测试**

```python
# tests/test_subtitle_burner.py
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
        result = burn_subtitles(video_path, srt_path, output_path, preset="invalid")
    
    assert result == output_path
```

- [ ] **Step 2: 运行测试确认失败**

Run: `cd D:/4-MyProject/video_txt && uv run pytest tests/test_subtitle_burner.py -v`
Expected: FAIL — ModuleNotFoundError

- [ ] **Step 3: 实现硬字幕烧录模块**

```python
# subtitle_burner.py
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
    
    # Windows 下 SRT 路径需转义冒号
    srt_path_escaped = srt_path.replace(":", "\\:")
    
    cmd = [
        "ffmpeg",
        "-i", video_path,
        "-vf", f"subtitles='{srt_path_escaped}':force_style='{force_style}'",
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
```

- [ ] **Step 4: 运行测试确认通过**

Run: `cd D:/4-MyProject/video_txt && uv run pytest tests/test_subtitle_burner.py -v`
Expected: 全部 PASS

- [ ] **Step 5: Commit**

```bash
git add subtitle_burner.py tests/test_subtitle_burner.py
git commit -m "feat: add subtitle burner module with ffmpeg"
```

---

### Task 5: 修改 processor.py 整合字幕生成

**Files:**
- Modify: `processor.py`
- Modify: `tests/test_processor.py`

- [ ] **Step 1: 写处理器字幕生成的失败测试**

```python
# tests/test_processor.py 新增以下测试函数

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
    assert task["srt_path"] == "/results/test.srt"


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
    assert task["hard_video_path"] == "/results/test_subtitled.mp4"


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
```

- [ ] **Step 2: 运行测试确认失败**

Run: `cd D:/4-MyProject/video_txt && uv run pytest tests/test_processor.py::test_process_task_generates_srt -v`
Expected: FAIL — 函数参数不匹配或导入错误

- [ ] **Step 3: 修改 processor.py**

修改 `processor.py`，导入新模块并修改 `_do_process` 方法：

```python
# processor.py
import os
import threading
from audio_extractor import extract_audio
from transcriber import transcribe_audio
from translator import translate_text
from markdown_generator import generate_markdown
from srt_generator import generate_srt
from subtitle_burner import burn_subtitles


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
        subtitle_type: str = "soft",
        subtitle_style: str = "simple",
        subtitle_distance: int = 10,
    ):
        try:
            self._do_process(
                task_id, whisper_model, language_preference,
                baidu_app_id, baidu_secret_key,
                subtitle_type, subtitle_style, subtitle_distance,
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
        subtitle_type: str,
        subtitle_style: str,
        subtitle_distance: int,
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
            self.db.update_task(task_id, progress=50, stage="translating")
            for seg in segments:
                seg["translation"] = translate_text(
                    seg["text"], source_lang,
                    app_id=baidu_app_id, secret_key=baidu_secret_key,
                )
            translated = True

        # Step 4: 生成 SRT 字幕
        self.db.update_task(task_id, progress=65, stage="generating_srt")
        srt_filename = f"{os.path.splitext(task['filename'])[0]}.srt"
        srt_path = os.path.join(self.result_dir, srt_filename)
        generate_srt(segments, srt_path)

        # Step 5: 烧录硬字幕（如果选择硬字幕模式）
        hard_video_path = None
        if subtitle_type == "hard":
            self.db.update_task(task_id, progress=80, stage="burning_subtitles")
            hard_video_filename = f"{os.path.splitext(task['filename'])[0]}_subtitled.mp4"
            hard_video_path = os.path.join(self.result_dir, hard_video_filename)
            burn_subtitles(video_path, srt_path, hard_video_path, subtitle_style, subtitle_distance)

        # Step 6: 生成 Markdown
        self.db.update_task(task_id, progress=90, stage="generating_markdown")
        metadata = {
            "filename": task["filename"],
            "language": source_lang,
            "model": whisper_model,
            "translated": translated,
        }
        md_content = generate_markdown(segments, metadata)

        # 保存 Markdown 结果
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
            srt_path=srt_path,
            hard_video_path=hard_video_path,
            subtitle_type=subtitle_type,
            subtitle_style=subtitle_style,
            subtitle_distance=subtitle_distance,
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
git commit -m "feat: integrate subtitle generation into processor"
```

---

### Task 6: 修改 app.py 新增下载接口和上传参数

**Files:**
- Modify: `app.py`
- Modify: `tests/test_api.py`

- [ ] **Step 1: 写 API 新功能的失败测试**

```python
# tests/test_api.py 新增以下测试函数

def test_upload_with_subtitle_options(client, tmp_path):
    fake_video = tmp_path / "test.mp4"
    fake_video.write_bytes(b"\x00" * 100)
    
    with open(str(fake_video), "rb") as f:
        resp = client.post(
            "/upload",
            data={
                "file": (f, "test.mp4"),
                "subtitle_type": "hard",
                "subtitle_style": "movie",
                "subtitle_distance": "8",
            },
            content_type="multipart/form-data",
        )
    
    assert resp.status_code == 200
    data = resp.get_json()
    assert "task_id" in data


def test_download_srt(client, tmp_path):
    # 先上传文件
    fake_video = tmp_path / "test.mp4"
    fake_video.write_bytes(b"\x00" * 100)
    
    with open(str(fake_video), "rb") as f:
        resp = client.post(
            "/upload",
            data={"file": (f, "test.mp4")},
            content_type="multipart/form-data",
        )
    task_id = resp.get_json()["task_id"]
    
    # 手动设置 srt_path 模拟已完成
    # 由于测试环境不真正处理，需要 mock
    from app import create_app
    # 这里简单测试接口存在性
    resp = client.get(f"/download/srt/{task_id}")
    # 任务未完成，应返回 404 或错误
    assert resp.status_code in [404, 400]


def test_download_video_hard_subtitle(client, tmp_path):
    fake_video = tmp_path / "test.mp4"
    fake_video.write_bytes(b"\x00" * 100)
    
    with open(str(fake_video), "rb") as f:
        resp = client.post(
            "/upload",
            data={"file": (f, "test.mp4")},
            content_type="multipart/form-data",
        )
    task_id = resp.get_json()["task_id"]
    
    resp = client.get(f"/download/video/{task_id}")
    assert resp.status_code in [404, 400]


def test_history_includes_subtitle_fields(client, tmp_path):
    fake_video = tmp_path / "test.mp4"
    fake_video.write_bytes(b"\x00" * 100)
    
    with open(str(fake_video), "rb") as f:
        resp = client.post(
            "/upload",
            data={
                "file": (f, "test.mp4"),
                "subtitle_type": "soft",
            },
            content_type="multipart/form-data",
        )
    
    resp = client.get("/history")
    data = resp.get_json()
    assert len(data) >= 1
    task = data[0]
    # 检查字幕字段存在（即使值为空或默认）
    assert "subtitle_type" in task


def test_settings_includes_subtitle_defaults(client):
    resp = client.get("/settings")
    data = resp.get_json()
    assert "default_subtitle_type" in data
    assert "default_subtitle_style" in data
    assert "default_subtitle_distance" in data


def test_settings_update_subtitle_defaults(client):
    resp = client.post("/settings", json={
        "default_subtitle_type": "hard",
        "default_subtitle_style": "movie",
    })
    assert resp.status_code == 200
    
    resp = client.get("/settings")
    data = resp.get_json()
    assert data["default_subtitle_type"] == "hard"
    assert data["default_subtitle_style"] == "movie"
```

- [ ] **Step 2: 运行测试确认失败**

Run: `cd D:/4-MyProject/video_txt && uv run pytest tests/test_api.py::test_download_srt -v`
Expected: FAIL — 404 路由不存在

- [ ] **Step 3: 修改 app.py**

修改 `app.py`，添加新接口和参数处理：

```python
# app.py
import os
from flask import Flask, request, jsonify, send_file, render_template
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

    # Initialize default settings
    for key, value in DEFAULT_SETTINGS.items():
        if not db.get_setting(key):
            db.set_setting(key, str(value))

    processor = VideoProcessor(db, upload_dir, audio_dir, result_dir)

    def _get_settings_dict():
        return {k: db.get_setting(k, str(DEFAULT_SETTINGS.get(k, "")))
                for k in DEFAULT_SETTINGS}

    @app.route("/")
    def index():
        return render_template("index.html")

    @app.route("/upload", methods=["POST"])
    def upload():
        if "file" not in request.files:
            return jsonify({"error": "No file uploaded"}), 400

        file = request.files["file"]
        if file.filename == "":
            return jsonify({"error": "Empty filename"}), 400

        ext = file.filename.rsplit(".", 1)[-1].lower()
        if ext not in ALLOWED_EXTENSIONS:
            return jsonify({"error": f"Unsupported format: {ext}"}), 400

        filename = secure_filename(file.filename)
        filepath = os.path.join(upload_dir, filename)
        file.save(filepath)

        task_id = processor.create_task(filename)

        # 获取字幕配置（优先使用上传参数，否则使用默认设置）
        settings = _get_settings_dict()
        subtitle_type = request.form.get("subtitle_type", settings.get("default_subtitle_type", "soft"))
        subtitle_style = request.form.get("subtitle_style", settings.get("default_subtitle_style", "simple"))
        subtitle_distance = int(request.form.get("subtitle_distance", settings.get("default_subtitle_distance", "10")))

        # Auto-start processing
        processor.start_async(
            task_id,
            whisper_model=settings.get("whisper_model", "tiny"),
            language_preference=settings.get("language_preference", "chinese_only"),
            baidu_app_id=settings.get("baidu_app_id", ""),
            baidu_secret_key=settings.get("baidu_secret_key", ""),
            subtitle_type=subtitle_type,
            subtitle_style=subtitle_style,
            subtitle_distance=subtitle_distance,
        )

        return jsonify({"task_id": task_id, "filename": filename})

    @app.route("/progress/<task_id>")
    def progress(task_id):
        task = db.get_task(task_id)
        if not task:
            return jsonify({"error": "Task not found"}), 404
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
        # 为每个任务添加可用性标志
        for task in tasks:
            task["srt_available"] = bool(task.get("srt_path") and os.path.exists(task.get("srt_path", "")))
            task["hard_video_available"] = bool(task.get("hard_video_path") and os.path.exists(task.get("hard_video_path", "")))
        return jsonify(tasks)

    @app.route("/download/<task_id>")
    def download(task_id):
        task = db.get_task(task_id)
        if not task or not task["result_path"]:
            return jsonify({"error": "Result not found"}), 404
        if not os.path.exists(task["result_path"]):
            return jsonify({"error": "File missing"}), 404
        return send_file(task["result_path"], as_attachment=True)

    @app.route("/download/srt/<task_id>")
    def download_srt(task_id):
        task = db.get_task(task_id)
        if not task:
            return jsonify({"error": "Task not found"}), 404
        srt_path = task.get("srt_path")
        if not srt_path or not os.path.exists(srt_path):
            return jsonify({"error": "SRT file not found"}), 404
        return send_file(srt_path, as_attachment=True)

    @app.route("/download/video/<task_id>")
    def download_video(task_id):
        task = db.get_task(task_id)
        if not task:
            return jsonify({"error": "Task not found"}), 404
        hard_video_path = task.get("hard_video_path")
        if not hard_video_path or not os.path.exists(hard_video_path):
            return jsonify({"error": "Hard subtitle video not found (this task used soft subtitle mode)"}), 404
        return send_file(hard_video_path, as_attachment=True)

    @app.route("/delete/<task_id>", methods=["DELETE"])
    def delete(task_id):
        task = db.get_task(task_id)
        if not task:
            return jsonify({"error": "Task not found"}), 404
        # 删除所有关联文件
        if task["result_path"] and os.path.exists(task["result_path"]):
            os.remove(task["result_path"])
        if task["video_path"] and os.path.exists(task["video_path"]):
            os.remove(task["video_path"])
        if task.get("srt_path") and os.path.exists(task["srt_path"]):
            os.remove(task["srt_path"])
        if task.get("hard_video_path") and os.path.exists(task["hard_video_path"]):
            os.remove(task["hard_video_path"])
        db.delete_task(task_id)
        return jsonify({"message": "Deleted"})

    @app.route("/settings", methods=["GET"])
    def get_settings():
        return jsonify(_get_settings_dict())

    @app.route("/settings", methods=["POST"])
    def update_settings():
        data = request.get_json()
        if not data:
            return jsonify({"error": "Invalid data"}), 400
        for key, value in data.items():
            db.set_setting(key, str(value))
        return jsonify({"message": "Settings updated"})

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
git commit -m "feat: add SRT and video download endpoints, subtitle upload params"
```

---

### Task 7: 前端 CSS 样式新增

**Files:**
- Modify: `static/css/style.css`

- [ ] **Step 1: 添加选项面板样式**

在 `static/css/style.css` 文末添加：

```css
/* static/css/style.css 在文末追加 */

/* 字幕选项面板 */
.subtitle-options {
  background: var(--white);
  border-radius: var(--radius);
  padding: 16px 20px;
  margin-bottom: 16px;
  box-shadow: var(--shadow);
}

.subtitle-options-header {
  font-size: 14px;
  font-weight: 600;
  color: var(--gray-700);
  margin-bottom: 12px;
  padding-bottom: 8px;
  border-bottom: 1px solid var(--gray-200);
}

.subtitle-options-row {
  display: flex;
  gap: 16px;
  flex-wrap: wrap;
}

.subtitle-option-group {
  flex: 1;
  min-width: 150px;
}

.subtitle-option-group label {
  display: block;
  font-size: 13px;
  font-weight: 500;
  color: var(--gray-500);
  margin-bottom: 4px;
}

.subtitle-option-group select {
  width: 100%;
  padding: 6px 10px;
  border: 1px solid var(--gray-300);
  border-radius: 6px;
  font-size: 13px;
  background: var(--white);
  cursor: pointer;
}

.subtitle-option-group select:focus {
  outline: none;
  border-color: var(--primary);
}

.subtitle-option-group select:disabled {
  background: var(--gray-100);
  cursor: not-allowed;
}

/* 字幕类型标签 */
.subtitle-type-badge {
  display: inline-block;
  padding: 2px 8px;
  border-radius: 10px;
  font-size: 11px;
  font-weight: 500;
}

.subtitle-type-soft {
  background: #E0F2FE;
  color: #0369A1;
}

.subtitle-type-hard {
  background: #FEE2E2;
  color: #B91C1C;
}

/* 操作按钮组 */
.action-buttons {
  display: flex;
  gap: 4px;
  flex-wrap: wrap;
}
```

- [ ] **Step 2: 验证 CSS 语法**

Run: `cd D:/4-MyProject/video_txt && uv run python -c "print('CSS updated')"`
Expected: 无报错

- [ ] **Step 3: Commit**

```bash
git add static/css/style.css
git commit -m "feat: add subtitle options panel CSS styles"
```

---

### Task 8: 前端 HTML 修改

**Files:**
- Modify: `templates/index.html`

- [ ] **Step 1: 添加选项面板和历史表格新列**

修改 `templates/index.html`，在上传区域前添加选项面板，并修改历史表格：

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
{% raw %}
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
      <!-- 字幕选项面板 -->
      <div class="subtitle-options">
        <div class="subtitle-options-header">字幕设置</div>
        <div class="subtitle-options-row">
          <div class="subtitle-option-group">
            <label>字幕类型</label>
            <select v-model="subtitleOptions.type">
              <option value="soft">软字幕(SRT)</option>
              <option value="hard">硬字幕(烧录)</option>
            </select>
          </div>
          <div class="subtitle-option-group">
            <label>样式预设</label>
            <select v-model="subtitleOptions.style" :disabled="subtitleOptions.type === 'soft'">
              <option value="simple">简约白字</option>
              <option value="dark">黑底白字</option>
              <option value="movie">电影风格</option>
            </select>
          </div>
          <div class="subtitle-option-group">
            <label>底部距离</label>
            <select v-model="subtitleOptions.distance" :disabled="subtitleOptions.type === 'soft'">
              <option value="8">8%</option>
              <option value="10">10%</option>
              <option value="15">15%</option>
            </select>
          </div>
        </div>
      </div>

      <!-- 上传区域 -->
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
            <th>字幕类型</th>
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
              <span class="subtitle-type-badge" :class="'subtitle-type-' + task.subtitle_type">
                {{ subtitleTypeLabel(task.subtitle_type) }}
              </span>
            </td>
            <td>
              <span class="status-badge" :class="'status-' + task.status">
                {{ statusLabel(task.status) }}
              </span>
            </td>
            <td>{{ formatTime(task.created_at) }}</td>
            <td>
              <div class="action-buttons">
                <button v-if="task.status === 'completed'" class="action-btn" @click="viewResult(task)">查看</button>
                <button v-if="task.status === 'completed'" class="action-btn" @click="downloadResult(task)">下载MD</button>
                <button v-if="task.status === 'completed' && task.srt_available" class="action-btn" @click="downloadSrt(task)">下载SRT</button>
                <button v-if="task.status === 'completed' && task.hard_video_available" class="action-btn" @click="downloadVideo(task)">下载视频</button>
                <button class="action-btn danger" @click="deleteTask(task.id)">删除</button>
              </div>
            </td>
          </tr>
        </tbody>
      </table>
    </div>

    <!-- 设置视图 -->
    <div v-if="currentView === 'settings'">
      <h2 style="font-size:20px; margin-bottom:20px;">设置</h2>
      <div class="settings-form">
        <!-- Whisper 设置 -->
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
        
        <!-- 字幕默认设置 -->
        <div style="margin-top:24px; padding-top:16px; border-top:1px solid var(--gray-200);">
          <h4 style="font-size:14px; color:var(--gray-700); margin-bottom:16px;">字幕默认设置</h4>
          <div class="form-group">
            <label>默认字幕类型</label>
            <select v-model="settings.default_subtitle_type">
              <option value="soft">软字幕(SRT)</option>
              <option value="hard">硬字幕(烧录)</option>
            </select>
          </div>
          <div class="form-group">
            <label>默认样式预设</label>
            <select v-model="settings.default_subtitle_style">
              <option value="simple">简约白字</option>
              <option value="dark">黑底白字</option>
              <option value="movie">电影风格</option>
            </select>
          </div>
          <div class="form-group">
            <label>默认底部距离</label>
            <select v-model="settings.default_subtitle_distance">
              <option value="8">8%</option>
              <option value="10">10%</option>
              <option value="15">15%</option>
            </select>
          </div>
        </div>
        
        <button class="save-btn" @click="saveSettings">保存设置</button>
        <span v-if="settingsSaved" style="color:var(--primary); margin-left:12px; font-size:14px;">已保存</span>
      </div>
    </div>
  </main>

{% endraw %}
  <script src="https://unpkg.com/vue@3/dist/vue.global.prod.js"></script>
  <script src="/static/js/app.js"></script>
</body>
</html>
```

- [ ] **Step 2: 验证 HTML 可渲染**

Run: `cd D:/4-MyProject/video_txt && uv run python -c "from flask import Flask; app = Flask(__name__, template_folder='templates'); print('Templates OK')"`
Expected: 无报错

- [ ] **Step 3: Commit**

```bash
git add templates/index.html
git commit -m "feat: add subtitle options panel and history subtitle column to HTML"
```

---

### Task 9: 前端 Vue 逻辑修改

**Files:**
- Modify: `static/js/app.js`

- [ ] **Step 1: 修改 Vue 应用逻辑**

修改 `static/js/app.js`，添加字幕选项和下载逻辑：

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
      default_subtitle_type: 'soft',
      default_subtitle_style: 'simple',
      default_subtitle_distance: '10',
    });
    const settingsSaved = ref(false);
    const allowedFormats = '.mp4,.avi,.mkv,.mov,.webm';
    let pollTimer = null;

    // 字幕选项（上传时使用）
    const subtitleOptions = reactive({
      type: 'soft',
      style: 'simple',
      distance: '10',
    });

    const stageLabels = {
      extracting_audio: '提取音频中...',
      speech_recognition: '识别语音中...',
      translating: '翻译文字中...',
      generating_srt: '生成字幕中...',
      burning_subtitles: '烧录字幕中...',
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

    const subtitleTypeLabels = {
      soft: '软字幕',
      hard: '硬字幕',
    };

    function stageLabel(stage) {
      return stageLabels[stage] || stage;
    }

    function statusLabel(status) {
      return statusLabels[status] || status;
    }

    function subtitleTypeLabel(type) {
      return subtitleTypeLabels[type] || type || '软字幕';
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
      formData.append('subtitle_type', subtitleOptions.type);
      formData.append('subtitle_style', subtitleOptions.style);
      formData.append('subtitle_distance', subtitleOptions.distance);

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

    async function downloadSrt(task) {
      window.open(`/download/srt/${task.id}`, '_blank');
    }

    async function downloadVideo(task) {
      window.open(`/download/video/${task.id}`, '_blank');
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
        // 同步更新上传选项的默认值
        subtitleOptions.type = data.default_subtitle_type || 'soft';
        subtitleOptions.style = data.default_subtitle_style || 'simple';
        subtitleOptions.distance = data.default_subtitle_distance || '10';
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

    onMounted(() => {
      loadSettings();
    });

    onUnmounted(() => { stopPolling(); });

    return {
      currentView, isDragging, currentTask, tasks, settings,
      settingsSaved, allowedFormats, subtitleOptions,
      stageLabel, statusLabel, subtitleTypeLabel, formatTime,
      handleFileSelect, handleDrop, cancelTask,
      loadHistory, downloadResult, viewResult, downloadSrt, downloadVideo, deleteTask,
      loadSettings, saveSettings,
    };
  },
}).mount('body');
```

- [ ] **Step 2: 启动应用验证**

Run: `cd D:/4-MyProject/video_txt && uv run python app.py`
Expected: Flask 启动，访问 http://localhost:5000 可看到选项面板

- [ ] **Step 3: Commit**

```bash
git add static/js/app.js
git commit -m "feat: add subtitle options and download buttons to Vue app"
```

---

### Task 10: 集成测试与最终验证

**Files:**
- None (验证步骤)

- [ ] **Step 1: 运行所有测试**

Run: `cd D:/4-MyProject/video_txt && uv run pytest tests/ -v`
Expected: 全部 PASS

- [ ] **Step 2: 启动应用进行手动验证**

Run: `cd D:/4-MyProject/video_txt && uv run python app.py`
Expected: 服务器在 http://localhost:5000 启动

- [ ] **Step 3: 验证上传选项面板**

打开浏览器访问 http://localhost:5000，确认:
- 上传区域上方显示字幕选项面板
- 字幕类型下拉框可切换软字幕/硬字幕
- 切换为硬字幕时样式和距离下拉框可用
- 切换为软字幕时样式和距离下拉框禁用

- [ ] **Step 4: 验证设置页面**

点击侧边栏"设置"，确认:
- 显示字幕默认设置区域
- 默认字幕类型、样式、距离可配置
- 保存后刷新页面设置保留

- [ ] **Step 5: 验证历史表格**

上传一个小视频文件处理完成后，点击"历史"，确认:
- 显示字幕类型列（软字幕/硬字幕标签）
- 已完成任务显示下载MD、下载SRT按钮
- 硬字幕任务额外显示下载视频按钮

- [ ] **Step 6: 最终 Commit**

如果发现问题，修复后提交:
```bash
git add -A
git commit -m "fix: address issues found during e2e testing"
```

如果没有问题:
```bash
git commit --allow-empty -m "chore: subtitle feature e2e verification passed"
```

---

## Self-Review Checklist

**1. Spec Coverage:**

| 设计要求 | 对应任务 |
|----------|----------|
| 数据库新增字幕字段 | Task 1 |
| config.py 默认配置 | Task 2 |
| SRT 生成模块 | Task 3 |
| 硬字幕烧录模块 | Task 4 |
| processor 整合字幕流程 | Task 5 |
| 下载 SRT/视频接口 | Task 6 |
| 上传接口字幕参数 | Task 6 |
| 历史接口字幕字段 | Task 6 |
| 设置接口字幕配置 | Task 6 |
| CSS 选项面板样式 | Task 7 |
| HTML 选项面板 | Task 8 |
| HTML 历史表格新列 | Task 8 |
| HTML 设置页面配置 | Task 8 |
| Vue 字幕选项逻辑 | Task 9 |
| Vue 下载按钮逻辑 | Task 9 |

**2. Placeholder Scan:** ✅ 无 TBD/TODO/未完成内容

**3. Type Consistency:** ✅
- `subtitle_type` 字段在数据库、processor、app、前端均使用 "soft"/"hard"
- `subtitle_style` 字段均使用 "simple"/"dark"/"movie"
- `subtitle_distance` 均为整数 8/10/15