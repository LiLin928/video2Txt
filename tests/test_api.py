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
