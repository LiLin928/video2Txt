---
name: VideoTXT 字幕功能设计
description: 视频字幕生成功能 - 支持软字幕(SRT)和硬字幕(烧录)
date: 2026-05-11
---

# VideoTXT 字幕功能设计文档

## 项目概述

在现有 VideoTXT 视频转文字工具基础上，新增字幕生成功能：
- 支持软字幕（SRT 文件）和硬字幕（烧录到视频）两种模式
- 用户可通过开关选择字幕类型
- 提供 3 种预设样式模板
- 历史记录显示字幕类型，并提供下载按钮

**技术约束：**
- 使用 ffmpeg 进行硬字幕烧录（项目已依赖）
- 保留现有 Markdown 下载功能
- CPU 运行，无 GPU

---

## 数据流设计

```
原视频上传
    ↓
音频提取 (ffmpeg) — 保留现有
    ↓
语音识别 (Whisper) — 保留现有
    ↓
segments 数据 (start/end/text)
    ↓
┌─────────────────────────────────────┐
│  根据用户选择的字幕类型分支：          │
│                                     │
│  软字幕(SRT):                        │
│    → srt_generator.py               │
│    → generate_markdown.py           │
│    → 输出: Markdown + SRT 文件       │
│                                     │
│  硬字幕(烧录):                       │
│    → srt_generator.py               │
│    → subtitle_burner.py             │
│    → generate_markdown.py           │
│    → 输出: Markdown + SRT + 新视频   │
│                                     │
│  两者都生成 Markdown 和 SRT          │
│  硬字幕额外输出带字幕的新视频          │
└─────────────────────────────────────┘
    ↓
数据库记录 (字幕类型、文件路径)
    ↓
前端展示 (类型标签、下载按钮)
```

---

## 输出文件清单

| 文件类型 | 说明 | 软字幕模式 | 硬字幕模式 |
|----------|------|------------|------------|
| 原视频 | 用户上传的视频 | ✓ 保留 | ✓ 保留 |
| Markdown | 语音转录内容（带时间戳） | ✓ 生成 | ✓ 生成 |
| SRT 字幕 | 软字幕文件 | ✓ 生成 | ✓ 生成 |
| 硬字幕视频 | 带烧录字幕的新视频 | ✗ | ✓ 生成 |

---

## 数据库设计

### tasks 表新增字段

```sql
-- 在现有 tasks 表新增以下字段
ALTER TABLE tasks ADD COLUMN subtitle_type TEXT DEFAULT 'soft';
ALTER TABLE tasks ADD COLUMN subtitle_style TEXT DEFAULT 'simple';
ALTER TABLE tasks ADD COLUMN subtitle_distance INTEGER DEFAULT 10;
ALTER TABLE tasks ADD COLUMN srt_path TEXT;
ALTER TABLE tasks ADD COLUMN hard_video_path TEXT;
```

**字段说明：**

| 字段 | 类型 | 说明 |
|------|------|------|
| subtitle_type | TEXT | 字幕类型：'soft' 或 'hard' |
| subtitle_style | TEXT | 预设样式名称：'simple'、'dark'、'movie' |
| subtitle_distance | INTEGER | 底部距离百分比：8、10、15 |
| srt_path | TEXT | SRT 文件路径（两种模式都生成） |
| hard_video_path | TEXT | 硬字幕视频路径（仅硬字幕模式有值） |

### settings 表新增配置

```sql
-- 默认字幕配置
INSERT INTO settings (key, value) VALUES ('default_subtitle_type', 'soft');
INSERT INTO settings (key, value) VALUES ('default_subtitle_style', 'simple');
INSERT INTO settings (key, value) VALUES ('default_subtitle_distance', '10');
```

---

## 模块设计

### 1. SRT 生成模块 (`srt_generator.py`)

**职责：** 将 Whisper 的 segments 数据转换为标准 SRT 格式文件。

**函数签名：**

```python
def generate_srt(segments: list[dict], output_path: str) -> str:
    """
    将 segments 转换为 SRT 格式并保存
    
    Args:
        segments: Whisper 输出的分段列表，每项包含 start, end, text
        output_path: SRT 文件保存路径
    
    Returns:
        生成的 SRT 文件路径
    """
```

**SRT 格式规范：**

```srt
1
00:00:00,000 --> 00:00:15,000
大家好，今天我们来讨论项目的进度情况。

2
00:00:15,000 --> 00:00:30,000
首先，上个月我们完成了第一阶段的开发。
```

**时间格式转换：**
- Whisper 输出：秒数（如 15.5）
- SRT 格式：`HH:MM:SS,mmm`（如 `00:00:15,500`）

**转换函数：**

```python
def format_srt_timestamp(seconds: float) -> str:
    """将秒数转换为 SRT 时间格式 HH:MM:SS,mmm"""
    hours = int(seconds // 3600)
    minutes = int((seconds % 3600) // 60)
    secs = int(seconds % 60)
    millis = int((seconds % 1) * 1000)
    return f"{hours:02d}:{minutes:02d}:{secs:02d},{millis:03d}"
```

---

### 2. 硬字幕烧录模块 (`subtitle_burner.py`)

**职责：** 使用 ffmpeg 将 SRT 字幕烧录到视频中，应用预设样式。

**函数签名：**

```python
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
```

**ffmpeg 命令结构：**

```bash
ffmpeg -i input.mp4 \
    -vf "subtitles=srt.srt:force_style='Fontsize=24,PrimaryColour=&HFFFFFF,MarginV=60'" \
    -c:a copy \
    output.mp4
```

**关键技术点：**
- 使用 `subtitles` 滤镜加载 SRT 文件
- 通过 `force_style` 参数应用样式
- `-c:a copy` 保持音频不变，仅重新编码视频
- Windows 下 SRT 路径需转义（将 `:` 替换为 `\\:`）

**预设样式参数映射：**

| 预设 | Fontsize | PrimaryColour | BackColour | Outline | OutlineColour |
|------|----------|---------------|------------|---------|---------------|
| simple | 24 | &HFFFFFF (白) | 无 | 0 | - |
| dark | 24 | &HFFFFFF (白) | &H80000000 (半透明黑) | 0 | - |
| movie | 32 | &HFFFFFF (白) | 无 | 2 | &H000000 (黑) |

**MarginV 计算方式：**

```python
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

# MarginV = 视频高度 * bottom_distance / 100
```

---

### 3. 处理流程修改 (`processor.py`)

**修改 `_do_process` 方法，新增字幕生成步骤：**

```python
def _do_process(self, task_id: str, ...):
    # Step 1-2: 提取音频、语音识别（保留现有）
    
    # Step 3: 生成 SRT 字幕
    self.db.update_task(task_id, progress=70, stage="generating_srt")
    srt_filename = f"{os.path.splitext(task['filename'])[0]}.srt"
    srt_path = os.path.join(self.result_dir, srt_filename)
    generate_srt(segments, srt_path)
    
    # Step 4: 烧录硬字幕（如果选择硬字幕模式）
    if subtitle_type == "hard":
        self.db.update_task(task_id, progress=85, stage="burning_subtitles")
        hard_video_filename = f"{os.path.splitext(task['filename'])[0]}_subtitled.mp4"
        hard_video_path = os.path.join(self.result_dir, hard_video_filename)
        burn_subtitles(video_path, srt_path, hard_video_path, preset, distance)
    
    # Step 5: 生成 Markdown（保留现有）
    ...
    
    # 更新数据库记录
    self.db.update_task(
        task_id,
        srt_path=srt_path,
        hard_video_path=hard_video_path if subtitle_type == "hard" else None,
        subtitle_type=subtitle_type,
        subtitle_style=preset,
        subtitle_distance=distance,
    )
```

---

## 前端设计

### 1. 上传区域选项面板

**位置：** 拖拽上传区域上方，展开显示。

**布局：**

```
┌─────────────────────────────────────────────┐
│  字幕设置                                    │
│  ─────────────────────────────────────────  │
│  字幕类型:  [ 软字幕(SRT) ▼ ]                 │
│  样式预设:  [ 简约白字 ▼ ]                    │
│  底部距离:  [ 10% ▼ ]                        │
└─────────────────────────────────────────────┘
│                                             │
│  ┌───────────────────────────────────────┐  │
│  │       拖拽视频文件到此处               │  │
│  │  支持 MP4, AVI, MKV, MOV, WebM        │  │
│  └───────────────────────────────────────┘  │
```

**下拉选项值：**

| 控件 | 选项值 |
|------|--------|
| 字幕类型 | `soft` (软字幕SRT) / `hard` (硬字幕烧录) |
| 样式预设 | `simple` (简约白字) / `dark` (黑底白字) / `movie` (电影风格) |
| 底部距离 | `8` (8%) / `10` (10%) / `15` (15%) |

**样式预设仅在硬字幕模式下生效，软字幕模式时该下拉框禁用。**

---

### 2. 历史记录表格修改

**新增列和操作按钮：**

| 列名 | 说明 |
|------|------|
| 文件名 | 原视频文件名 |
| 语言 | 识别的语言 |
| **字幕类型** | 新增：显示"软字幕"或"硬字幕" |
| 状态 | 处理状态 |
| 时间 | 创建时间 |
| **操作** | 新增下载按钮 |

**操作按钮：**

| 按钮 | 显示条件 | 功能 |
|------|----------|------|
| 查看 | 所有任务 | 打开 Markdown 预览 |
| 下载MD | 已完成 | 下载 Markdown 文件 |
| **下载SRT** | 已完成且 srt_available=true | 下载 SRT 字幕文件 |
| **下载视频** | 已完成且 hard_video_available=true | 下载硬字幕视频 |
| 删除 | 所有任务 | 删除任务及所有关联文件 |

---

### 3. 设置页面修改

**新增配置项：**

```
┌─────────────────────────────────────────────┐
│  字幕设置                                    │
│  ─────────────────────────────────────────  │
│  默认字幕类型:  [ 软字幕(SRT) ▼ ]             │
│  默认样式预设:  [ 简约白字 ▼ ]                │
│  默认底部距离:  [ 10% ▼ ]                    │
└─────────────────────────────────────────────┘
```

**逻辑：** 上传时的选项面板默认值从设置读取，用户可临时修改。

---

## 后端 API 设计

### 1. 修改上传接口 (`POST /upload`)

**请求参数新增（FormData）：**

| 参数 | 类型 | 说明 |
|------|------|------|
| file | File | 视频文件 |
| **subtitle_type** | String | 字幕类型：soft/hard |
| **subtitle_style** | String | 样式预设：simple/dark/movie |
| **subtitle_distance** | String | 底部距离：8/10/15 |

**响应：**

```json
{
  "task_id": "abc123",
  "filename": "test.mp4"
}
```

---

### 2. 新增下载接口

| 接口 | 方法 | 功能 | 成功响应 |
|------|------|------|----------|
| `/download/srt/<task_id>` | GET | 下载 SRT 字幕 | 文件下载 |
| `/download/video/<task_id>` | GET | 下载硬字幕视频 | 文件下载 |

**错误响应：**

```json
{
  "error": "SRT 文件不存在"
}
// 或
{
  "error": "硬字幕视频不存在（此任务使用软字幕模式）"
}
```

---

### 3. 修改历史接口 (`GET /history`)

**响应字段新增：**

```json
[
  {
    "id": "abc123",
    "filename": "test.mp4",
    "source_lang": "zh",
    "status": "completed",
    "subtitle_type": "hard",
    "subtitle_style": "simple",
    "subtitle_distance": 10,
    "srt_available": true,
    "hard_video_available": true,
    "created_at": "2025-05-11 14:30"
  }
]
```

**新增字段说明：**

| 字段 | 类型 | 说明 |
|------|------|------|
| subtitle_type | String | 字幕类型：soft/hard |
| subtitle_style | String | 样式预设名称 |
| subtitle_distance | Integer | 底部距离百分比 |
| srt_available | Boolean | SRT 文件是否可下载 |
| hard_video_available | Boolean | 硬字幕视频是否可下载 |

---

### 4. 修改设置接口 (`GET/POST /settings`)

**新增配置项：**

```json
{
  "whisper_model": "tiny",
  "language_preference": "chinese_only",
  "baidu_app_id": "",
  "baidu_secret_key": "",
  
  // 新增
  "default_subtitle_type": "soft",
  "default_subtitle_style": "simple",
  "default_subtitle_distance": "10"
}
```

---

## 文件结构变更

```
video_txt/
├── srt_generator.py        # 新增：SRT 生成模块
├── subtitle_burner.py      # 新增：硬字幕烧录模块
├── processor.py            # 修改：整合字幕生成流程
├── database.py             # 修改：新增字段
├── app.py                  # 修改：新增下载接口
├── config.py               # 修改：新增默认配置
├── templates/index.html    # 修改：选项面板、历史表格
├── static/js/app.js        # 修改：Vue 逻辑
└── static/css/style.css    # 修改：选项面板样式
```

---

## 预设样式详细参数

### 简约白字 (simple)

| 参数 | 值 |
|------|-----|
| Fontsize | 24 |
| PrimaryColour | &HFFFFFF (白色) |
| BackColour | 无 |
| Outline | 0 |
| 默认底部距离 | 10% |

### 黑底白字 (dark)

| 参数 | 值 |
|------|-----|
| Fontsize | 24 |
| PrimaryColour | &HFFFFFF (白色) |
| BackColour | &H80000000 (半透明黑色背景框) |
| Outline | 0 |
| 默认底部距离 | 15% |

### 电影风格 (movie)

| 参数 | 值 |
|------|-----|
| Fontsize | 32 |
| PrimaryColour | &HFFFFFF (白色) |
| BackColour | 无 |
| Outline | 2 (黑色描边) |
| OutlineColour | &H000000 |
| 默认底部距离 | 8% |

---

## 实现优先级

| 优先级 | 任务 | 说明 |
|--------|------|------|
| P0 | SRT 生成模块 | 核心功能，两种模式都依赖 |
| P0 | 数据库字段扩展 | 存储字幕配置和文件路径 |
| P1 | 硬字幕烧录模块 | 硬字幕模式核心 |
| P1 | 前端选项面板 | 用户配置入口 |
| P1 | 历史表格修改 | 显示字幕类型和下载按钮 |
| P2 | 设置页面配置 | 默认值配置 |
| P2 | 下载接口 | 文件下载功能 |

---

## 测试要点

| 测试项 | 验证内容 |
|--------|----------|
| SRT 格式正确性 | 时间戳格式、序号连续性 |
| 软字幕流程 | 上传 → 生成 SRT + Markdown |
| 硬字幕流程 | 上传 → 生成 SRT + Markdown + 新视频 |
| 预设样式效果 | 三种预设的视觉效果正确 |
| 底部距离计算 | 不同距离参数对应正确位置 |
| 下载功能 | SRT、视频文件可正确下载 |
| 设置持久化 | 默认配置保存和读取 |
| 历史显示 | 字幕类型标签正确显示 |