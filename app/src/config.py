"""Runtime configuration for the Discord AI companion."""

from __future__ import annotations

import os
from pathlib import Path


DISCORD_TOKEN = os.environ.get("DISCORD_TOKEN") or os.environ.get("SHIINA_DISCORD_TOKEN", "")
ALLOWED_CHANNEL_ID = int(os.environ.get("ALLOWED_CHANNEL_ID", "0") or "0")
ALLOWED_USER_ID = int(os.environ.get("ALLOWED_USER_ID", "0") or "0")


def _resolve_data_dir() -> Path:
    env_value = os.environ.get("DATA_DIR", "").strip()
    if env_value:
        return Path(env_value)
    if Path("/app/data").exists():
        return Path("/app/data")
    return Path(__file__).resolve().parents[2] / "data"


def _resolve_character_path() -> Path:
    env_value = os.environ.get("CHARACTER_FILE", "").strip()
    if env_value:
        return Path(env_value)
    if Path("/app/Character.md").exists():
        return Path("/app/Character.md")
    return Path(__file__).resolve().parents[2] / "Character.md"


DATA_DIR = _resolve_data_dir()
LOGS_DIR = DATA_DIR / "logs"
SUMMARIES_DIR = DATA_DIR / "summaries"
CHARACTER_FILE = _resolve_character_path()

MEMORY_TURNS = int(os.environ.get("MEMORY_TURNS", "8") or "8")
STARTUP_MESSAGE = os.environ.get("STARTUP_MESSAGE", "").strip()
FALLBACK_MESSAGE = os.environ.get(
    "FALLBACK_MESSAGE",
    "ごめん、いま返答を作れませんでした。少し時間を置いてもう一度話しかけてください。",
)

ENABLE_LOGGING = os.environ.get("ENABLE_LOGGING", "true").strip().lower() in {
    "1",
    "true",
    "yes",
    "on",
}
ENABLE_SUMMARY_CONTEXT = os.environ.get("ENABLE_SUMMARY_CONTEXT", "false").strip().lower() in {
    "1",
    "true",
    "yes",
    "on",
}
SUMMARY_RECENT_MESSAGES = int(os.environ.get("SUMMARY_RECENT_MESSAGES", "40") or "40")
SUMMARY_REFRESH_MESSAGES = int(os.environ.get("SUMMARY_REFRESH_MESSAGES", "20") or "20")

BRAVE_SEARCH_API_KEY = os.environ.get("BRAVE_SEARCH_API_KEY", "")

LLM_PROVIDERS: list[dict] = []
LLM_PROVIDER_MAP: dict[str, dict] = {}


def _register_provider(provider: dict) -> None:
    LLM_PROVIDERS.append(provider)
    LLM_PROVIDER_MAP[provider["key"]] = provider


openai_key = os.environ.get("OPENAI_API_KEY", "")
if openai_key:
    _register_provider(
        {
            "key": "openai",
            "label": os.environ.get("OPENAI_MODEL", "gpt-4.1-mini"),
            "name": "OpenAI",
            "api_url": os.environ.get("OPENAI_API_URL", "https://api.openai.com/v1"),
            "api_key": openai_key,
            "model": os.environ.get("OPENAI_MODEL", "gpt-4.1-mini"),
            "max_tokens": int(os.environ.get("OPENAI_MAX_TOKENS", "1024") or "1024"),
            "temperature": float(os.environ.get("OPENAI_TEMPERATURE", "0.7") or "0.7"),
            "timeout": int(os.environ.get("OPENAI_TIMEOUT", "60") or "60"),
        }
    )

google_key = os.environ.get("GOOGLE_AI_API_KEY", "")
if google_key:
    _register_provider(
        {
            "key": "gemini",
            "label": os.environ.get("GEMINI_MODEL", "gemini-2.5-flash"),
            "name": "Google AI Studio",
            "api_url": "https://generativelanguage.googleapis.com/v1beta/openai",
            "api_key": google_key,
            "model": os.environ.get("GEMINI_MODEL", "gemini-2.5-flash"),
            "max_tokens": int(os.environ.get("GEMINI_MAX_TOKENS", "1024") or "1024"),
            "temperature": float(os.environ.get("GEMINI_TEMPERATURE", "0.7") or "0.7"),
            "timeout": int(os.environ.get("GEMINI_TIMEOUT", "120") or "120"),
        }
    )

cerebras_key = os.environ.get("CEREBRAS_API_KEY", "")
if cerebras_key:
    _register_provider(
        {
            "key": "cerebras",
            "label": os.environ.get("CEREBRAS_MODEL", "gpt-oss-120b"),
            "name": "Cerebras",
            "api_url": "https://api.cerebras.ai/v1",
            "api_key": cerebras_key,
            "model": os.environ.get("CEREBRAS_MODEL", "gpt-oss-120b"),
            "max_tokens": int(os.environ.get("CEREBRAS_MAX_TOKENS", "1024") or "1024"),
            "temperature": float(os.environ.get("CEREBRAS_TEMPERATURE", "0.7") or "0.7"),
            "timeout": int(os.environ.get("CEREBRAS_TIMEOUT", "30") or "30"),
        }
    )

groq_key = os.environ.get("GROQ_API_KEY", "")
if groq_key:
    _register_provider(
        {
            "key": "groq",
            "label": os.environ.get("GROQ_MODEL", "llama-3.3-70b-versatile"),
            "name": "Groq",
            "api_url": "https://api.groq.com/openai/v1",
            "api_key": groq_key,
            "model": os.environ.get("GROQ_MODEL", "llama-3.3-70b-versatile"),
            "max_tokens": int(os.environ.get("GROQ_MAX_TOKENS", "1024") or "1024"),
            "temperature": float(os.environ.get("GROQ_TEMPERATURE", "0.7") or "0.7"),
            "timeout": int(os.environ.get("GROQ_TIMEOUT", "30") or "30"),
        }
    )

DEFAULT_MODEL_KEY = os.environ.get("DEFAULT_MODEL", "").strip().lower()
if DEFAULT_MODEL_KEY not in LLM_PROVIDER_MAP:
    DEFAULT_MODEL_KEY = LLM_PROVIDERS[0]["key"] if LLM_PROVIDERS else ""
