"""JSONL log collector merged from the former Sasaki bot."""

from __future__ import annotations

import json
import logging
from datetime import datetime, timedelta, timezone
from pathlib import Path

logger = logging.getLogger(__name__)
JST = timezone(timedelta(hours=9))


class LogCollector:
    def __init__(self, logs_dir: Path):
        self.logs_dir = logs_dir
        self.logs_dir.mkdir(parents=True, exist_ok=True)

    def append(self, message) -> None:
        now = datetime.now(JST)
        path = self.logs_dir / f"{now.strftime('%Y-%m-%d')}.jsonl"
        entry = {
            "ts": now.isoformat(),
            "guild_id": message.guild.id if message.guild else 0,
            "channel_id": message.channel.id,
            "channel_name": getattr(message.channel, "name", ""),
            "message_id": message.id,
            "author_id": message.author.id,
            "author": message.author.display_name,
            "bot": message.author.bot,
            "content": message.content,
        }
        try:
            with path.open("a", encoding="utf-8") as handle:
                handle.write(json.dumps(entry, ensure_ascii=False) + "\n")
        except Exception as exc:
            logger.error("Failed to append log: %s", exc)

    def append_bot_response(self, *, channel, bot_user, content: str) -> None:
        now = datetime.now(JST)
        path = self.logs_dir / f"{now.strftime('%Y-%m-%d')}.jsonl"
        entry = {
            "ts": now.isoformat(),
            "guild_id": channel.guild.id if getattr(channel, "guild", None) else 0,
            "channel_id": channel.id,
            "channel_name": getattr(channel, "name", ""),
            "message_id": 0,
            "author_id": bot_user.id if bot_user else 0,
            "author": bot_user.display_name if bot_user else "assistant",
            "bot": True,
            "content": content,
        }
        try:
            with path.open("a", encoding="utf-8") as handle:
                handle.write(json.dumps(entry, ensure_ascii=False) + "\n")
        except Exception as exc:
            logger.error("Failed to append bot response log: %s", exc)

    def load_recent(self, *, channel_id: int, limit: int) -> list[dict]:
        entries: list[dict] = []
        for path in self._log_files():
            try:
                with path.open("r", encoding="utf-8") as handle:
                    for line in handle:
                        line = line.strip()
                        if not line:
                            continue
                        entry = json.loads(line)
                        if entry.get("channel_id") == channel_id:
                            entries.append(entry)
            except Exception as exc:
                logger.error("Failed to read %s: %s", path, exc)
        entries.sort(key=lambda item: item.get("ts", ""))
        return entries[-limit:]

    def _log_files(self) -> list[Path]:
        if not self.logs_dir.exists():
            return []
        return sorted(self.logs_dir.glob("*.jsonl"))
