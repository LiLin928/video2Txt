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
