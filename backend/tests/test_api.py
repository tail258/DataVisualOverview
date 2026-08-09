from __future__ import annotations

import json
import os
import sqlite3
from pathlib import Path


def project_payload() -> dict:
    return {
        "title": "群落丰度",
        "code": "def render(params): return f'<p>{params[\"threshold\"]}</p>'",
        "parameters": [
            {
                "name": "threshold",
                "label": "阈值",
                "min_value": 0,
                "max_value": 1,
                "step": 0.1,
                "default_value": 0.5,
            }
        ],
    }


def test_project_lifecycle(client):
    created = client.post("/api/projects", json=project_payload())
    assert created.status_code == 201
    project = created.json()
    assert project["title"] == "群落丰度"
    assert project["parameters"][0]["name"] == "threshold"

    listed = client.get("/api/projects")
    assert listed.status_code == 200
    assert [item["id"] for item in listed.json()] == [project["id"]]

    updated = client.patch(
        f"/api/projects/{project['id']}",
        json={"title": "新名称", "is_pinned": True},
    )
    assert updated.status_code == 200
    assert updated.json()["title"] == "新名称"
    assert updated.json()["is_pinned"] is True

    deleted = client.delete(f"/api/projects/{project['id']}")
    assert deleted.status_code == 204
    assert client.get(f"/api/projects/{project['id']}").status_code == 404


def test_project_is_stored_as_folder_files(client):
    created = client.post("/api/projects", json=project_payload()).json()
    project_directory = Path(os.environ["PROJECTS_PATH"]) / created["id"]

    metadata_path = project_directory / "metadata.json"
    code_path = project_directory / "code.py"
    parameters_path = project_directory / "parameters.json"

    assert metadata_path.is_file()
    assert code_path.is_file()
    assert parameters_path.is_file()
    assert json.loads(metadata_path.read_text(encoding="utf-8"))["title"] == "群落丰度"
    assert "render(params)" in code_path.read_text(encoding="utf-8")
    assert json.loads(parameters_path.read_text(encoding="utf-8"))[0]["name"] == "threshold"


def test_legacy_sqlite_database_is_migrated(tmp_path, monkeypatch):
    database_path = tmp_path / "projects.db"
    projects_path = tmp_path / "projects"
    monkeypatch.setenv("DATABASE_PATH", str(database_path))
    monkeypatch.setenv("PROJECTS_PATH", str(projects_path))

    with sqlite3.connect(database_path) as connection:
        connection.execute(
            """
            CREATE TABLE projects (
                id TEXT PRIMARY KEY,
                title TEXT NOT NULL,
                code TEXT NOT NULL,
                parameters_json TEXT NOT NULL,
                is_pinned INTEGER NOT NULL DEFAULT 0,
                created_at TEXT NOT NULL,
                updated_at TEXT NOT NULL
            )
            """
        )
        connection.execute(
            """
            INSERT INTO projects (
                id, title, code, parameters_json, is_pinned, created_at, updated_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?)
            """,
            (
                "legacy-project",
                "旧项目",
                "def render(params): return '<p>ok</p>'",
                json.dumps(project_payload()["parameters"], ensure_ascii=False),
                1,
                "2026-07-07T00:00:00+00:00",
                "2026-07-07T00:00:01+00:00",
            ),
        )

    from app import database

    database.initialize_database()
    migrated = database.get_project("legacy-project")

    assert migrated is not None
    assert migrated["title"] == "旧项目"
    assert migrated["is_pinned"] is True
    assert (projects_path / "legacy-project" / "metadata.json").is_file()
    assert database_path.is_file()


def test_parameter_definition_validation(client):
    payload = project_payload()
    payload["parameters"][0]["max_value"] = 0
    response = client.post("/api/projects", json=payload)
    assert response.status_code == 422
    assert "最大值" in response.text


def test_render_endpoint_uses_default_and_validates_bounds(client):
    project = client.post("/api/projects", json=project_payload()).json()

    rendered = client.post(
        f"/api/projects/{project['id']}/render",
        json={"parameters": {}},
    )
    assert rendered.status_code == 200
    assert "0.5" in rendered.json()["html"]

    invalid = client.post(
        f"/api/projects/{project['id']}/render",
        json={"parameters": {"threshold": 2}},
    )
    assert invalid.status_code == 422
    assert "必须位于" in invalid.json()["detail"]
