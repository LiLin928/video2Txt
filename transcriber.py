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
