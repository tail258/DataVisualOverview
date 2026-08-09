from __future__ import annotations

import json
import os
import subprocess
import sys
import tempfile
import time
from pathlib import Path

from .schemas import RenderResponse


RUNNER_PATH = Path(__file__).with_name("runner.py")
RENDER_TIMEOUT_SECONDS = 20


def render_project_code(code: str, parameters: dict[str, float]) -> RenderResponse:
    started_at = time.perf_counter()
    with tempfile.TemporaryDirectory(prefix="visualization-job-") as temporary_directory:
        temporary_path = Path(temporary_directory)
        job_path = temporary_path / "job.json"
        result_path = temporary_path / "result.json"
        job_path.write_text(
            json.dumps(
                {"code": code, "parameters": parameters},
                ensure_ascii=False,
            ),
            encoding="utf-8",
        )

        environment = os.environ.copy()
        environment["PYTHONUTF8"] = "1"
        environment["MPLBACKEND"] = "Agg"

        try:
            completed = subprocess.run(
                [sys.executable, str(RUNNER_PATH), str(job_path), str(result_path)],
                capture_output=True,
                text=True,
                encoding="utf-8",
                errors="replace",
                timeout=RENDER_TIMEOUT_SECONDS,
                env=environment,
                cwd=temporary_path,
                check=False,
            )
        except subprocess.TimeoutExpired:
            return RenderResponse(
                error=f"运行超过 {RENDER_TIMEOUT_SECONDS} 秒，任务已自动停止。",
                duration_ms=round((time.perf_counter() - started_at) * 1000),
            )

        duration_ms = round((time.perf_counter() - started_at) * 1000)
        if not result_path.exists():
            details = completed.stderr.strip() or completed.stdout.strip()
            return RenderResponse(
                error=details or "渲染进程没有返回结果。",
                duration_ms=duration_ms,
            )

        try:
            result = json.loads(result_path.read_text(encoding="utf-8"))
        except (json.JSONDecodeError, OSError) as error:
            return RenderResponse(
                error=f"无法读取渲染结果：{error}",
                duration_ms=duration_ms,
            )

        return RenderResponse(
            html=result.get("html"),
            error=result.get("error"),
            duration_ms=duration_ms,
        )

