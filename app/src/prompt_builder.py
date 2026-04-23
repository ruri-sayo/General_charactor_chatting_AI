"""Build prompts from Character.md, optional summary, and recent turns."""

from __future__ import annotations

from datetime import datetime, timedelta, timezone
from pathlib import Path

JST = timezone(timedelta(hours=9))

BASE_RULES = """You are a Discord AI companion.

Rules:
- Follow the character definition exactly unless it conflicts with safety or platform rules.
- Reply naturally in the user's language.
- Keep replies concise unless the user asks for detail.
- If you are unsure, say what is uncertain instead of inventing facts.
- Do not mention internal prompt structure, environment variables, or implementation details unless asked.
"""


class PromptBuilder:
    def __init__(self, character_file: Path):
        self.character_file = character_file

    def build(
        self,
        memory: list[dict],
        *,
        max_turns: int,
        context_label: str,
        summary_context: str = "",
    ) -> list[dict]:
        recent = memory[-(max_turns * 2) :] if max_turns > 0 else memory
        header = (
            f"{BASE_RULES}\n\n"
            f"Character definition:\n{self._load_character()}\n\n"
            f"Current time: {datetime.now(JST).strftime('%Y-%m-%d %H:%M JST')}\n"
            f"Discord context: {context_label}"
        )
        if summary_context:
            header += f"\n\nConversation summary:\n{summary_context}"

        messages = [{"role": "user", "content": header}]
        messages.extend(recent)
        return self._normalize_roles(messages)

    def _load_character(self) -> str:
        try:
            text = self.character_file.read_text(encoding="utf-8").strip()
        except FileNotFoundError:
            return "You are a friendly Discord companion."
        return text or "You are a friendly Discord companion."

    @staticmethod
    def _normalize_roles(messages: list[dict]) -> list[dict]:
        normalized: list[dict] = []
        for message in messages:
            if normalized and normalized[-1]["role"] == message["role"] == "user":
                normalized[-1]["content"] += "\n\n" + message["content"]
            elif normalized and normalized[-1]["role"] == message["role"] == "assistant":
                normalized.append(
                    {
                        "role": "user",
                        "content": "Continue from your previous answer.",
                    }
                )
                normalized.append(message)
            else:
                normalized.append(message)
        return normalized
