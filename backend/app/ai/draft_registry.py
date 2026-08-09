from __future__ import annotations

import hashlib
import json
import secrets
import time
from threading import Lock

from ..schemas import ParameterDefinition


_DRAFT_TTL_SECONDS = 30 * 60
_lock = Lock()
_pending_drafts: dict[str, tuple[str, float]] = {}


def _fingerprint(code: str, parameters: list[ParameterDefinition]) -> str:
    payload = {
        "code": code,
        "parameters": [parameter.model_dump(mode="json") for parameter in parameters],
    }
    encoded = json.dumps(payload, sort_keys=True, separators=(",", ":"), ensure_ascii=False)
    return hashlib.sha256(encoded.encode("utf-8")).hexdigest()


def _remove_expired(now: float) -> None:
    expired = [token for token, (_, expires_at) in _pending_drafts.items() if expires_at <= now]
    for token in expired:
        del _pending_drafts[token]


def register_draft(code: str, parameters: list[ParameterDefinition]) -> str:
    token = secrets.token_urlsafe(32)
    with _lock:
        now = time.monotonic()
        _remove_expired(now)
        _pending_drafts[token] = (_fingerprint(code, parameters), now + _DRAFT_TTL_SECONDS)
    return token


def is_pending_draft(code: str, parameters: list[ParameterDefinition]) -> bool:
    fingerprint = _fingerprint(code, parameters)
    with _lock:
        _remove_expired(time.monotonic())
        return any(item_fingerprint == fingerprint for item_fingerprint, _ in _pending_drafts.values())


def consume_draft(token: str) -> bool:
    with _lock:
        _remove_expired(time.monotonic())
        registered = _pending_drafts.get(token)
        if registered is None:
            return False
        del _pending_drafts[token]
        return True
