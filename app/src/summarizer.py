"""Optional conversation summarizer for long-running channels."""

from __future__ import annotations


SUMMARY_PROMPT = """Summarize the Discord conversation state in Japanese.

Keep only durable context that can help future replies:
- user preferences and recurring topics
- decisions, promises, and open questions
- important facts the companion should remember

Existing summary:
{existing_summary}

Recent logs:
{recent_logs}

Return a concise summary. Do not include raw log formatting.
"""


class Summarizer:
    def __init__(
        self,
        llm_client,
        log_collector,
        store,
        *,
        recent_messages: int,
        refresh_messages: int,
    ):
        self.llm = llm_client
        self.log_collector = log_collector
        self.store = store
        self.recent_messages = recent_messages
        self.refresh_messages = refresh_messages

    async def refresh_if_needed(self, *, channel_id: int, provider_key: str) -> str:
        record = self.store.load(channel_id)
        logs = self.log_collector.load_recent(
            channel_id=channel_id,
            limit=self.recent_messages,
        )
        if not logs:
            return record.get("summary", "")

        old_count = int(record.get("message_count", 0) or 0)
        if record.get("summary") and len(logs) - old_count < self.refresh_messages:
            return record.get("summary", "")

        recent_logs = self._format_logs(logs)
        prompt = [
            {
                "role": "user",
                "content": SUMMARY_PROMPT.format(
                    existing_summary=record.get("summary") or "None",
                    recent_logs=recent_logs,
                ),
            }
        ]
        summary = await self.llm.chat_completion(
            prompt,
            provider_key=provider_key,
            max_tokens=700,
            temperature=0.2,
        )
        if summary:
            self.store.save(channel_id, summary=summary, message_count=len(logs))
            return summary
        return record.get("summary", "")

    @staticmethod
    def _format_logs(logs: list[dict]) -> str:
        lines = []
        for entry in logs:
            lines.append(
                f"[{entry.get('ts', '')}] {entry.get('author', 'unknown')}: {entry.get('content', '')}"
            )
        return "\n".join(lines)
