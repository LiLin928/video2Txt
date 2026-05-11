---
name: VideoTXT 设计文档
description: 视频转文字工具 - 完整设计规格
date: 2026-05-11
---

# VideoTXT - 视频转文字工具设计文档

## 项目概述

VideoTXT 是一个本地视频转文字工具，支持：
- 上传本地视频文件
- 提取音频并识别语音
- 中文视频直接输出中文文字
- 外语视频识别后翻译成中文
- 结果保存为 Markdown 格式
- 历史记录管理

**技术约束**：
- 无 GPU，使用 CPU 运行
- 使用小模型（Whisper tiny/base）
- Python 3.10 + uv 包管理
- Flask + HTML/Vue 前端

---

## 系统架构

### 架构图

```
┌─────────────────┐    ┌─────────────────┐    ┌─────────────────┐
│   前端层        │    │   后端层        │    │   处理层        │
│ Flask + Vue     │───▶│ Flask API       │───▶│ Python 核心     │
├─────────────────┤    ├─────────────────┤    ├─────────────────┤
│ • 上传组件      │    │ • /upload       │    │ • 音频提取      │
│ • 进度面板      │    │ • /process      │    │   (ffmpeg)      │
│ • 历史管理      │    │ • /progress     │    │ • 语音识别      │
│ • 结果预览      │    │ • /history      │    │   (Whisper)     │
│ • 设置页面      │    │ • /download     │    │ • 外语翻译      │
│                 │    │                 │    │   (API)         │
│                 │    │                 │    │ • 结果存储      │
└─────────────────┘    └─────────────────┘    └─────────────────┘
```

### 数据流

```
视频文件 → ffmpeg提取音频 → Whisper语音识别 → (可选:翻译API) → Markdown输出
```

---

## 前端设计

### 设计系统

| 属性 | 值 |
|------|-----|
| **风格** | Micro-interactions |
| **主色** | #0D9488 (Teal) |
| **强调色** | #EA580C (Orange) |
| **背景色** | #F0FDFA |
| **字体** | Plus Jakarta Sans |

### 页面布局：侧边栏布局

```
┌────────────────────────────────────────────────────────┐
│  侧边栏 (160px)     │        主内容区                    │
│  ─────────────────  │  ──────────────────────────────── │
│  VideoTXT           │                                   │
│  ┌───────────────┐  │  ┌─────────────────────────────┐  │
│  │ 上传 (当前)   │  │  │                             │  │
│  ├───────────────┤  │  │   拖拽上传区域              │  │
│  │ 历史          │  │  │                             │  │
│  ├───────────────┤  │  │   ┌───────────────────────┐ │  │
│  │ 设置          │  │  │   │ 实时状态面板          │ │  │
│  └───────────────┘  │  │   │ 进度条 + 当前片段    │ │  │
│                     │  │   └───────────────────────┘ │  │
│                     │  └─────────────────────────────┘  │
└────────────────────────────────────────────────────────┘
```

### 核心组件

#### 1. 上传组件
- 拖拽上传区域
- 支持格式：MP4, AVI, MKV, MOV, WebM
- 文件大小限制显示
- 上传后自动开始处理

#### 2. 实时状态面板
- 进度条（百分比）
- 当前处理阶段：提取音频 / 识别语音 / 翻译文字
- 当前音频片段时间戳（如 "02:35 - 02:45"）
- 取消处理按钮

#### 3. 历史列表
- 表格形式：文件名 | 语言 | 状态 | 时间 | 操作
- 状态：处理中 / 已完成 / 失败
- 操作：查看 | 下载 Markdown | 删除 | 重新处理

#### 4. 设置页面
- Whisper 模型选择：tiny / base / small
- 翻译 API 配置：API Key 输入
- 输出目录设置
- 语言偏好：仅中文 / 中文+翻译

---

## 后端 API 设计

### 接口列表

| 接口 | 方法 | 功能 |
|------|------|------|
| `/upload` | POST | 上传视频文件 |
| `/process` | POST | 开始处理任务 |
| `/progress/<task_id>` | GET | 查询处理进度 |
| `/history` | GET | 获取历史记录列表 |
| `/download/<task_id>` | GET | 下载 Markdown 结果 |
| `/delete/<task_id>` | DELETE | 删除任务记录 |
| `/settings` | GET/POST | 获取/更新设置 |

### 进度响应格式

```json
{
  "task_id": "abc123",
  "status": "processing",
  "progress": 45,
  "stage": "speech_recognition",
  "current_segment": "02:35 - 02:45",
  "estimated_time": 120
}
```

---

## 处理模块设计

### 1. 音频提取模块

```python
def extract_audio(video_path: str) -> str:
    """使用 ffmpeg 提取音频为 WAV 格式"""
    # 输出: 16kHz 单声道 WAV (Whisper 最佳输入格式)
```

### 2. 语音识别模块

```python
def transcribe_audio(audio_path: str, model_size: str = "tiny") -> dict:
    """使用 Whisper 识别语音"""
    # 返回: {"text": "...", "segments": [...], "language": "zh"}
```

### 3. 翻译模块

```python
def translate_text(text: str, source_lang: str) -> str:
    """调用翻译 API 将外语翻译成中文"""
    # 支持源语言: en, ja, ko, fr, de, etc.
```

### 4. Markdown 生成模块

```python
def generate_markdown(text: str, metadata: dict) -> str:
    """生成带时间戳的 Markdown 文件"""
    # 格式: 标题 + 元信息 + 分段文字
```

---

## 数据存储设计

### 目录结构

```
video_txt/
├── videos/           # 上传的原始视频
├── audio/            # 提取的音频文件（临时）
├── results/          # 输出的 Markdown 文件
├── video_txt.db      # SQLite 数据库
├── app.py            # Flask 主程序
├── processor.py      # 处理核心模块
├── templates/        # HTML 模板
├── static/           # 静态资源 (JS/CSS)
└── pyproject.toml    # uv 项目配置
```

### SQLite 表结构

```sql
-- 任务表
CREATE TABLE tasks (
    id TEXT PRIMARY KEY,
    filename TEXT NOT NULL,
    video_path TEXT,
    result_path TEXT,
    source_lang TEXT,
    status TEXT DEFAULT 'pending',
    progress INTEGER DEFAULT 0,
    created_at TIMESTAMP,
    completed_at TIMESTAMP
);

-- 设置表
CREATE TABLE settings (
    key TEXT PRIMARY KEY,
    value TEXT
);
```

---

## Markdown 输出格式

```markdown
# 视频转录：meeting.mp4

## 元信息
- **源文件**: meeting.mp4
- **语言**: 中文
- **处理时间**: 2024-01-15 14:30
- **模型**: Whisper tiny

---

## 转录内容

[00:00 - 00:15]
大家好，今天我们来讨论项目的进度情况。

[00:15 - 00:30]
首先，上个月我们完成了第一阶段的开发...

[00:30 - 00:45]
接下来我们需要关注以下几个方面...

---

*由 VideoTXT 自动生成*
```

---

## 核心依赖

| 依赖 | 版本 | 用途 |
|------|------|------|
| `ffmpeg` | 系统安装 | 音频提取 |
| `openai-whisper` | 最新 | 语音识别 |
| `flask` | 3.x | Web 后端 |
| `requests` | 2.x | 翻译 API 调用 |
| `sqlite3` | 内置 | 数据存储 |

### 外部服务

- **翻译 API**: 百度翻译 API 或有道翻译 API（用户自行配置 API Key）

---

## 实现计划概要

### Phase 1: 项目初始化
- 创建项目结构
- 配置 uv + pyproject.toml
- 安装核心依赖

### Phase 2: 后端核心
- 音频提取模块
- Whisper 识别模块
- 翻译模块
- Markdown 生成

### Phase 3: Flask API
- 实现所有接口
- 任务队列管理
- 进度追踪

### Phase 4: 前端界面
- HTML 模板 + Vue 3
- 上传组件
- 进度面板
- 历史列表
- 设置页面

### Phase 5: 测试与优化
- 单元测试
- 性能优化（长视频处理）
- 错误处理完善

---

## 预估工作量

| 阶段 | 预估时间 |
|------|----------|
| Phase 1 | 30 分钟 |
| Phase 2 | 2 小时 |
| Phase 3 | 1.5 小时 |
| Phase 4 | 3 小时 |
| Phase 5 | 1 小时 |
| **总计** | **约 7-8 小时** |

---

## 备注

- 长视频（>30分钟）处理时间较长，建议提示用户
- Whisper tiny 模型约 39MB，base 约 74MB
- CPU 模式下，1分钟音频约需 30-60 秒处理（取决于硬件）
- 翻译 API 需用户自行申请和配置