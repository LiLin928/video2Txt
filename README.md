# VideoTXT - 视频转文字工具

将视频文件自动转换为带时间戳的文字文档，支持字幕生成功能。

## 功能特性

- **语音识别**：使用 Whisper 模型自动识别视频中的语音
- **文字翻译**：支持百度翻译 API，可将外语内容翻译为中文
- **Markdown 输出**：生成带时间戳的 Markdown 文档，方便阅读和编辑
- **字幕生成**：
  - **软字幕**：生成 SRT 字幕文件，可在播放器中加载
  - **硬字幕**：将字幕烧录到视频中，无需播放器支持
- **多种样式预设**：简约白字、黑底白字、电影风格
- **Web 界面**：简洁易用的网页操作界面

## 支持格式

- MP4
- AVI
- MKV
- MOV
- WebM

## 安装

### 前置要求

- Python 3.10+
- [ffmpeg](https://ffmpeg.org/download.html)（用于音频提取和字幕烧录）

### 安装步骤

```bash
# 克隆项目
git clone https://github.com/your-repo/video_txt.git
cd video_txt

# 创建虚拟环境并安装依赖
uv sync

# 或使用 pip
pip install -e .
```

## 使用方法

### 启动服务

```bash
python app.py
```

服务启动后访问 http://localhost:5000

### Web 界面操作

1. **上传页面**：
   - 拖拽视频文件到上传区域
   - 选择字幕类型（软字幕/硬字幕）
   - 选择样式预设和底部距离（硬字幕时生效）

2. **历史页面**：
   - 查看所有处理记录
   - 下载 Markdown 文档
   - 下载 SRT 字幕文件（软字幕）
   - 下载带字幕视频（硬字幕）
   - 删除记录

3. **设置页面**：
   - 选择 Whisper 模型（tiny/base/small）
   - 设置语言偏好（仅中文/中文+翻译）
   - 配置百度翻译 API
   - 设置字幕默认参数

## 配置说明

### Whisper 模型选择

| 模型 | 大小 | 速度 | 准确度 |
|------|------|------|--------|
| tiny | 39MB | 最快 | 基础 |
| base | 74MB | 快 | 推荐 |
| small | 244MB | 较慢 | 较高 |

### 百度翻译 API

如需翻译功能，请在设置页面配置：
- 百度翻译 App ID
- 百度翻译 Secret Key

申请地址：[百度翻译开放平台](https://fanyi-api.baidu.com/)

### 字幕样式预设

| 预设 | 效果 |
|------|------|
| 简约白字 | 白色文字，无背景 |
| 黑底白字 | 白色文字，半透明黑色背景 |
| 电影风格 | 白色文字，黑色描边 |

### 字幕位置

底部距离可选择：8%、10%、15%

## 技术架构

```
video_txt/
├── app.py              # Flask 应用入口
├── config.py           # 配置文件
├── database.py         # SQLite 数据库操作
├── processor.py        # 视频处理协调器
├── audio_extractor.py  # 音频提取模块
├── transcriber.py      # Whisper 语音识别
├── translator.py       # 百度翻译模块
├── markdown_generator.py # Markdown 文档生成
├── srt_generator.py    # SRT 字幕生成
├── subtitle_burner.py  # ffmpeg 字幕烧录
├── static/             # 前端静态资源
│   ├── css/style.css
│   ├── js/app.js
├── templates/          # HTML 模板
│   ├── index.html
├── tests/              # 测试文件
└── videos/             # 上传视频存储
└── audio/              # 临时音频文件
└── results/            # 输出结果文件
```

## API 接口

| 接口 | 方法 | 说明 |
|------|------|------|
| `/` | GET | Web 界面 |
| `/upload` | POST | 上传视频文件 |
| `/progress/<task_id>` | GET | 获取处理进度 |
| `/history` | GET | 获取历史记录 |
| `/download/<task_id>` | GET | 下载 Markdown 文件 |
| `/download/srt/<task_id>` | GET | 下载 SRT 字幕 |
| `/download/video/<task_id>` | GET | 下载带字幕视频 |
| `/delete/<task_id>` | DELETE | 删除任务记录 |
| `/settings` | GET/POST | 获取/更新设置 |

## 开发

### 运行测试

```bash
python -m pytest tests/ -v
```

### 项目结构

采用模块化设计，每个功能独立封装：
- 数据库使用 SQLite，支持多线程访问
- 处理流程异步执行，不阻塞 Web 服务
- 前端使用 Vue 3（CDN），无需构建

## 许可证

MIT License