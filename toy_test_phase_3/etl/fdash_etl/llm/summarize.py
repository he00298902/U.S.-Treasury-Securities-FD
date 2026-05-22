"""OpenAI-compatible LLM client (vLLM / TGI / any /v1/chat/completions server).

Default config targets vLLM serving Qwen2.5-7B-Instruct-AWQ on :8001.
"""
from __future__ import annotations

import httpx

from ..config import settings

DEFAULT_SYSTEM = (
    "你是金融助理。請用繁體中文 100 字內摘要使用者提供的英文文件,"
    "聚焦對美國利率、通膨與債券市場的影響。只輸出摘要,不要解釋。"
)
MAX_INPUT_CHARS = 8000
HTTP_TIMEOUT = 300.0


def summarize_zh(text: str, system: str = DEFAULT_SYSTEM) -> str:
    """Send text to OpenAI-compatible chat completions endpoint; return Chinese summary."""
    if not text or not text.strip():
        return ""
    body = {
        "model": settings.llm_model,
        "messages": [
            {"role": "system", "content": system},
            {"role": "user", "content": text[:MAX_INPUT_CHARS]},
        ],
        "temperature": 0.3,
        "max_tokens": 300,
    }
    headers = {"Authorization": f"Bearer {settings.llm_api_key}"}
    with httpx.Client(timeout=HTTP_TIMEOUT) as client:
        r = client.post(
            f"{settings.llm_base_url}/chat/completions",
            json=body,
            headers=headers,
        )
        r.raise_for_status()
        data = r.json()
        return data["choices"][0]["message"]["content"].strip()


def is_llm_up() -> bool:
    """Probe the OpenAI-compatible /v1/models endpoint."""
    try:
        headers = {"Authorization": f"Bearer {settings.llm_api_key}"}
        with httpx.Client(timeout=3.0) as client:
            r = client.get(f"{settings.llm_base_url}/models", headers=headers)
            return r.status_code == 200
    except Exception:
        return False
