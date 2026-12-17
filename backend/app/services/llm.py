"""One place that talks to the optional AI provider (any OpenAI-compatible chat API)."""
import httpx

from ..core import config


def llm_enabled() -> bool:
    return bool(config.LLM_API_KEY and config.LLM_BASE_URL and config.LLM_MODEL)


def chat(system: str, user: str) -> str:
    response = httpx.post(
        f"{config.LLM_BASE_URL}/chat/completions",
        headers={"Authorization": f"Bearer {config.LLM_API_KEY}"},
        json={"model": config.LLM_MODEL,
              "messages": [{"role": "system", "content": system}, {"role": "user", "content": user}]},
        timeout=20)
    response.raise_for_status()
    return response.json()["choices"][0]["message"]["content"]
