"""Unified LLM client — Anthropic SDK or any OpenAI-compatible API via httpx."""
import anthropic
import httpx
from loguru import logger

from app.core.config import settings

__all__ = ["llm_complete", "is_ai_configured", "get_summary_model", "get_assist_model"]

# Default models per provider
_DEFAULT_SUMMARY = {"anthropic": "claude-haiku-4-5-20251001"}
_DEFAULT_ASSIST = {"anthropic": "claude-sonnet-4-6"}


def _effective_api_key() -> str:
    """Return configured AI API key, falling back to legacy ANTHROPIC_API_KEY."""
    return settings.ai_api_key or settings.anthropic_api_key


def is_ai_configured() -> bool:
    return bool(_effective_api_key())


def get_summary_model() -> str:
    if settings.ai_summary_model:
        return settings.ai_summary_model
    return _DEFAULT_SUMMARY.get(settings.ai_provider, "")


def get_assist_model() -> str:
    if settings.ai_assist_model:
        return settings.ai_assist_model
    return _DEFAULT_ASSIST.get(settings.ai_provider, "")


def _anthropic_complete(prompt: str, model: str, max_tokens: int) -> str:
    client = anthropic.Anthropic(api_key=_effective_api_key())
    message = client.messages.create(
        model=model,
        max_tokens=max_tokens,
        messages=[{"role": "user", "content": prompt}],
    )
    return message.content[0].text.strip()


async def _openai_compat_complete(prompt: str, model: str, max_tokens: int) -> str:
    base_url = (settings.ai_base_url or "https://api.openai.com/v1").rstrip("/")
    headers = {
        "Authorization": f"Bearer {_effective_api_key()}",
        "Content-Type": "application/json",
    }
    payload = {
        "model": model,
        "max_tokens": max_tokens,
        "messages": [{"role": "user", "content": prompt}],
    }
    async with httpx.AsyncClient(timeout=60.0) as client:
        resp = await client.post(f"{base_url}/chat/completions", json=payload, headers=headers)
        resp.raise_for_status()
        data = resp.json()
        return data["choices"][0]["message"]["content"].strip()


async def llm_complete(prompt: str, model: str, max_tokens: int = 1024) -> str:
    """
    Call the configured LLM provider and return the text response.
    Raises on API / network error.
    """
    if not model:
        raise ValueError("model must be specified")
    logger.debug(f"LLM call: provider={settings.ai_provider!r} model={model!r}")
    if settings.ai_provider == "anthropic":
        return _anthropic_complete(prompt, model, max_tokens)
    return await _openai_compat_complete(prompt, model, max_tokens)
