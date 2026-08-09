from __future__ import annotations

import asyncio
import json
import os
from dataclasses import dataclass
from typing import Any, Protocol

import httpx


class ModelConfigurationError(RuntimeError):
    """模型服务未配置或配置无效。"""


class ModelServiceError(RuntimeError):
    """模型服务未能提供可用的结构化响应。"""


@dataclass(frozen=True)
class ModelSettings:
    api_key: str
    base_url: str
    model: str
    timeout_seconds: int

    @classmethod
    def from_environment(cls) -> "ModelSettings":
        api_key = os.getenv("AI_API_KEY") or os.getenv("DASHSCOPE_API_KEY")
        base_url = os.getenv("AI_BASE_URL")
        model = os.getenv("AI_MODEL")
        if not api_key:
            raise ModelConfigurationError("未配置 AI_API_KEY（或 DASHSCOPE_API_KEY）")
        if not base_url:
            raise ModelConfigurationError("未配置 AI_BASE_URL")
        if not model:
            raise ModelConfigurationError("未配置 AI_MODEL")
        try:
            timeout_seconds = int(os.getenv("AI_REQUEST_TIMEOUT_SECONDS", "60"))
        except ValueError as error:
            raise ModelConfigurationError("AI_REQUEST_TIMEOUT_SECONDS 必须是整数") from error
        if timeout_seconds <= 0:
            raise ModelConfigurationError("AI_REQUEST_TIMEOUT_SECONDS 必须大于 0")
        return cls(
            api_key=api_key,
            base_url=base_url.rstrip("/"),
            model=model,
            timeout_seconds=timeout_seconds,
        )


class JsonModelClient(Protocol):
    async def complete_json(
        self,
        *,
        system_prompt: str,
        user_payload: dict[str, Any],
    ) -> dict[str, Any]: ...


class OpenAICompatibleModelClient:
    def __init__(self, settings: ModelSettings) -> None:
        self._settings = settings

    @property
    def model_name(self) -> str:
        return self._settings.model

    async def complete_json(
        self,
        *,
        system_prompt: str,
        user_payload: dict[str, Any],
    ) -> dict[str, Any]:
        request_payload = {
            "model": self._settings.model,
            "messages": [
                {"role": "system", "content": system_prompt},
                {
                    "role": "user",
                    "content": json.dumps(user_payload, ensure_ascii=False),
                },
            ],
            "response_format": {"type": "json_object"},
            "temperature": 0.2,
        }
        headers = {
            "Authorization": f"Bearer {self._settings.api_key}",
            "Content-Type": "application/json",
        }
        endpoint = f"{self._settings.base_url}/chat/completions"

        for attempt in range(2):
            try:
                async with httpx.AsyncClient(timeout=self._settings.timeout_seconds) as client:
                    response = await client.post(endpoint, headers=headers, json=request_payload)
                if response.status_code == 429 or response.status_code >= 500:
                    if attempt == 0:
                        await asyncio.sleep(0.4)
                        continue
                    raise ModelServiceError("模型服务暂时不可用，请稍后重试")
                response.raise_for_status()
                payload = response.json()
                content = payload["choices"][0]["message"]["content"]
                parsed = json.loads(content)
                if not isinstance(parsed, dict):
                    raise ModelServiceError("模型未返回 JSON 对象")
                return parsed
            except (httpx.TimeoutException, httpx.TransportError):
                if attempt == 0:
                    await asyncio.sleep(0.4)
                    continue
                raise ModelServiceError("模型服务请求超时，请稍后重试") from None
            except (KeyError, IndexError, TypeError, json.JSONDecodeError):
                raise ModelServiceError("模型返回格式无效，请重试") from None
            except httpx.HTTPStatusError as error:
                if error.response.status_code in {401, 403}:
                    raise ModelServiceError("模型服务认证失败，请检查服务端配置") from None
                raise ModelServiceError("模型服务请求失败，请稍后重试") from None
        raise ModelServiceError("模型服务暂时不可用，请稍后重试")


def create_model_client() -> OpenAICompatibleModelClient:
    return OpenAICompatibleModelClient(ModelSettings.from_environment())
