from __future__ import annotations

import json
import os
import shutil
import sqlite3
import uuid
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from .schemas import ProjectCreate, ProjectPatch


METADATA_FILE_NAME = "metadata.json"
CODE_FILE_NAME = "code.py"
PARAMETERS_FILE_NAME = "parameters.json"
AI_CONTEXT_FILE_NAME = "ai_context.json"


def get_data_directory() -> Path:
    return Path(__file__).resolve().parents[1] / "data"


def get_database_path() -> Path:
    """返回旧 SQLite 数据库路径，仅用于自动迁移和兼容旧说明。"""
    configured_path = os.getenv("DATABASE_PATH")
    if configured_path:
        return Path(configured_path)
    return get_data_directory() / "projects.db"


def get_projects_directory() -> Path:
    """返回当前文件夹存储根目录。"""
    configured_path = os.getenv("PROJECTS_PATH")
    if configured_path:
        return Path(configured_path)
    return get_data_directory() / "projects"


def utc_now() -> str:
    return datetime.now(UTC).isoformat()


def project_directory(project_id: str) -> Path:
    return get_projects_directory() / project_id


def safe_project_directory(project_id: str) -> Path:
    """确保项目路径不会逃出项目存储目录。"""
    root = get_projects_directory().resolve()
    target = (root / project_id).resolve()
    if target != root and root in target.parents:
        return target
    raise ValueError("项目路径无效")


def write_json(path: Path, payload: Any) -> None:
    """以 UTF-8 无 BOM JSON 写入文件，并尽量避免半写入。"""
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary_path = path.with_suffix(f"{path.suffix}.tmp")
    temporary_path.write_text(
        json.dumps(payload, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    temporary_path.replace(path)


def read_json(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def write_project_files(project: dict[str, Any]) -> None:
    directory = project_directory(project["id"])
    directory.mkdir(parents=True, exist_ok=True)
    write_json(
        directory / METADATA_FILE_NAME,
        {
            "id": project["id"],
            "title": project["title"],
            "is_pinned": bool(project["is_pinned"]),
            "created_at": project["created_at"],
            "updated_at": project["updated_at"],
        },
    )
    (directory / CODE_FILE_NAME).write_text(project["code"], encoding="utf-8")
    write_json(directory / PARAMETERS_FILE_NAME, project["parameters"])


def read_project_from_directory(directory: Path) -> dict[str, Any] | None:
    metadata_path = directory / METADATA_FILE_NAME
    code_path = directory / CODE_FILE_NAME
    parameters_path = directory / PARAMETERS_FILE_NAME
    if not metadata_path.is_file() or not code_path.is_file() or not parameters_path.is_file():
        return None

    try:
        metadata = read_json(metadata_path)
        parameters = read_json(parameters_path)
        code = code_path.read_text(encoding="utf-8")
    except (OSError, json.JSONDecodeError):
        return None

    return {
        "id": str(metadata["id"]),
        "title": str(metadata["title"]),
        "code": code,
        "parameters": list(parameters),
        "is_pinned": bool(metadata.get("is_pinned", False)),
        "created_at": str(metadata["created_at"]),
        "updated_at": str(metadata["updated_at"]),
        "is_ai_generated": (directory / AI_CONTEXT_FILE_NAME).is_file(),
    }


def row_to_project(row: sqlite3.Row) -> dict[str, Any]:
    return {
        "id": row["id"],
        "title": row["title"],
        "code": row["code"],
        "parameters": json.loads(row["parameters_json"]),
        "is_pinned": bool(row["is_pinned"]),
        "created_at": row["created_at"],
        "updated_at": row["updated_at"],
    }


def read_legacy_projects() -> list[dict[str, Any]]:
    """读取旧 SQLite 项目；旧文件不存在或格式不对时静默跳过。"""
    database_path = get_database_path()
    if not database_path.is_file():
        return []

    try:
        with sqlite3.connect(database_path) as connection:
            connection.row_factory = sqlite3.Row
            rows = connection.execute("SELECT * FROM projects").fetchall()
    except sqlite3.Error:
        return []
    return [row_to_project(row) for row in rows]


def migrate_legacy_database() -> None:
    """把旧 SQLite 中尚未迁移的项目写入文件夹存储。"""
    for project in read_legacy_projects():
        directory = project_directory(project["id"])
        if directory.exists():
            continue
        write_project_files(project)


def initialize_database() -> None:
    get_projects_directory().mkdir(parents=True, exist_ok=True)
    migrate_legacy_database()


def list_projects() -> list[dict[str, Any]]:
    initialize_database()
    projects = []
    for directory in get_projects_directory().iterdir():
        if not directory.is_dir():
            continue
        project = read_project_from_directory(directory)
        if project is not None:
            projects.append(project)
    return sorted(
        projects,
        key=lambda project: (project["is_pinned"], project["updated_at"]),
        reverse=True,
    )


def get_project(project_id: str) -> dict[str, Any] | None:
    initialize_database()
    directory = project_directory(project_id)
    if not directory.is_dir():
        return None
    return read_project_from_directory(directory)


def create_project(payload: ProjectCreate) -> dict[str, Any]:
    project_id = str(uuid.uuid4())
    now = utc_now()
    project = {
        "id": project_id,
        "title": payload.title.strip(),
        "code": payload.code,
        "parameters": [parameter.model_dump() for parameter in payload.parameters],
        "is_pinned": False,
        "created_at": now,
        "updated_at": now,
    }
    write_project_files(project)

    created_project = get_project(project_id)
    if created_project is None:
        raise RuntimeError("项目创建后无法读取")
    return created_project


def update_project(project_id: str, payload: ProjectPatch) -> dict[str, Any] | None:
    existing = get_project(project_id)
    if existing is None:
        return None

    existing["title"] = payload.title.strip() if payload.title is not None else existing["title"]
    existing["is_pinned"] = (
        payload.is_pinned if payload.is_pinned is not None else existing["is_pinned"]
    )
    existing["updated_at"] = utc_now()
    write_project_files(existing)
    return get_project(project_id)


def delete_project(project_id: str) -> bool:
    directory = safe_project_directory(project_id)
    if not directory.is_dir():
        return False
    shutil.rmtree(directory)
    return True


def write_ai_context(project_id: str, context: dict[str, Any]) -> None:
    directory = safe_project_directory(project_id)
    if not directory.is_dir():
        raise ValueError("项目不存在")
    write_json(directory / AI_CONTEXT_FILE_NAME, context)


def read_ai_context(project_id: str) -> dict[str, Any] | None:
    directory = safe_project_directory(project_id)
    context_path = directory / AI_CONTEXT_FILE_NAME
    if not context_path.is_file():
        return None
    try:
        context = read_json(context_path)
    except (OSError, json.JSONDecodeError):
        return None
    return context if isinstance(context, dict) else None
