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

    def create_task(self, filename: str, subtitle_type: str = None,
                    subtitle_style: str = None, subtitle_distance: int = None) -> str:
        video_path = os.path.join(self.upload_dir, filename)
        return self.db.create_task(filename, video_path, subtitle_type, subtitle_style, subtitle_distance)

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
            self.db.update_task(task_id, progress=60, stage="translating")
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

        # Step 5: 烧录硬字幕（如果需要）
        hard_video_path = None
        if subtitle_type == "hard":
            self.db.update_task(task_id, progress=80, stage="burning_subtitles")
            hard_video_filename = f"{os.path.splitext(task['filename'])[0]}_subtitled.mp4"
            hard_video_path = os.path.join(self.result_dir, hard_video_filename)
            burn_subtitles(
                video_path, srt_path, hard_video_path,
                preset=subtitle_style, bottom_distance=subtitle_distance,
            )

        # Step 6: 生成 Markdown
        self.db.update_task(task_id, progress=85, stage="generating_markdown")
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
