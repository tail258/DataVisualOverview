from __future__ import annotations

import os
import sys
from pathlib import Path

import pytest
from fastapi.testclient import TestClient


BACKEND_PATH = Path(__file__).resolve().parents[1]
if str(BACKEND_PATH) not in sys.path:
    sys.path.insert(0, str(BACKEND_PATH))


@pytest.fixture
def client(tmp_path: Path):
    database_path = tmp_path / "test-projects.db"
    projects_path = tmp_path / "projects"
    previous_path = os.environ.get("DATABASE_PATH")
    previous_projects_path = os.environ.get("PROJECTS_PATH")
    os.environ["DATABASE_PATH"] = str(database_path)
    os.environ["PROJECTS_PATH"] = str(projects_path)

    from app.main import app

    with TestClient(app) as test_client:
        yield test_client

    if previous_path is None:
        os.environ.pop("DATABASE_PATH", None)
    else:
        os.environ["DATABASE_PATH"] = previous_path

    if previous_projects_path is None:
        os.environ.pop("PROJECTS_PATH", None)
    else:
        os.environ["PROJECTS_PATH"] = previous_projects_path
