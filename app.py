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

        # Get subtitle options from form data
        subtitle_type = request.form.get("subtitle_type")
        subtitle_style = request.form.get("subtitle_style")
        subtitle_distance = request.form.get("subtitle_distance")

        task_id = processor.create_task(
            filename,
            subtitle_type=subtitle_type,
            subtitle_style=subtitle_style,
            subtitle_distance=subtitle_distance,
        )

        # Auto-start processing
        settings = _get_settings_dict()

        # Use form values or settings defaults for subtitle options
        final_subtitle_type = subtitle_type or settings.get("default_subtitle_type", "soft")
        final_subtitle_style = subtitle_style or settings.get("default_subtitle_style", "simple")
        final_subtitle_distance = int(subtitle_distance) if subtitle_distance else int(settings.get("default_subtitle_distance", "10"))

        processor.start_async(
            task_id,
            whisper_model=settings.get("whisper_model", "tiny"),
            language_preference=settings.get("language_preference", "chinese_only"),
            baidu_app_id=settings.get("baidu_app_id", ""),
            baidu_secret_key=settings.get("baidu_secret_key", ""),
            subtitle_type=final_subtitle_type,
            subtitle_style=final_subtitle_style,
            subtitle_distance=final_subtitle_distance,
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
        # Add availability flags for each task
        for task in tasks:
            task["srt_available"] = bool(task.get("srt_path")) and os.path.exists(task["srt_path"]) if task.get("srt_path") else False
            task["hard_video_available"] = bool(task.get("hard_video_path")) and os.path.exists(task["hard_video_path"]) if task.get("hard_video_path") else False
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
            return jsonify({"error": "SRT file not available"}), 404
        return send_file(srt_path, as_attachment=True)

    @app.route("/download/video/<task_id>")
    def download_video(task_id):
        task = db.get_task(task_id)
        if not task:
            return jsonify({"error": "Task not found"}), 404
        hard_video_path = task.get("hard_video_path")
        if not hard_video_path or not os.path.exists(hard_video_path):
            return jsonify({"error": "Hard-subtitled video not available"}), 404
        return send_file(hard_video_path, as_attachment=True)

    @app.route("/delete/<task_id>", methods=["DELETE"])
    def delete(task_id):
        task = db.get_task(task_id)
        if not task:
            return jsonify({"error": "Task not found"}), 404
        # Delete result file
        if task["result_path"] and os.path.exists(task["result_path"]):
            os.remove(task["result_path"])
        # Delete video file
        if task["video_path"] and os.path.exists(task["video_path"]):
            os.remove(task["video_path"])
        # Delete SRT file
        if task.get("srt_path") and os.path.exists(task["srt_path"]):
            os.remove(task["srt_path"])
        # Delete hard-subtitled video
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
