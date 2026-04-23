"""Discord bot for a Character.md based AI companion."""

from __future__ import annotations

import logging
from collections import defaultdict

import discord
from discord import app_commands

import config
from llm_client import LLMClient
from log_collector import LogCollector
from prompt_builder import PromptBuilder
from search_service import SearchService
from summarizer import Summarizer
from summary_store import SummaryStore

logger = logging.getLogger(__name__)


class CompanionBot(discord.Client):
    def __init__(self):
        intents = discord.Intents.default()
        intents.message_content = True
        super().__init__(intents=intents)
        self.tree = app_commands.CommandTree(self)
        self.llm = LLMClient(
            providers=config.LLM_PROVIDERS,
            fallback_message=config.FALLBACK_MESSAGE,
        )
        self.prompt_builder = PromptBuilder(config.CHARACTER_FILE)
        self.log_collector = LogCollector(config.LOGS_DIR)
        self.summary_store = SummaryStore(config.SUMMARIES_DIR)
        self.summarizer = Summarizer(
            self.llm,
            self.log_collector,
            self.summary_store,
            recent_messages=config.SUMMARY_RECENT_MESSAGES,
            refresh_messages=config.SUMMARY_REFRESH_MESSAGES,
        )
        self.search_service = SearchService(config.BRAVE_SEARCH_API_KEY)
        self.memory: dict[int, list[dict]] = defaultdict(list)
        self.channel_model_keys: dict[int, str] = {}
        self._max_memory_size = config.MEMORY_TURNS * 2 + 4
        self._register_commands()

    async def setup_hook(self):
        synced = await self.tree.sync()
        logger.info("Synced %d global commands: %s", len(synced), [c.name for c in synced])

    @staticmethod
    def _is_active_channel(channel: discord.abc.GuildChannel | discord.Thread | None) -> bool:
        if not config.ALLOWED_CHANNEL_ID:
            return True
        if channel is None:
            return False
        return channel.id == config.ALLOWED_CHANNEL_ID

    @staticmethod
    def _get_context_label(channel: discord.abc.GuildChannel | discord.Thread) -> str:
        return f"channel:{getattr(channel, 'name', channel.id)}"

    def _register_commands(self) -> None:
        @self.tree.command(
            name="model",
            description="Change or view the model for this channel.",
        )
        @app_commands.describe(model="Model key to use in this channel")
        async def model_command(
            interaction: discord.Interaction,
            model: str | None = None,
        ):
            if not self._is_allowed_user(interaction.user.id):
                await interaction.response.send_message("This command is restricted.", ephemeral=True)
                return

            channel_id = interaction.channel_id
            current_key = self._get_channel_model_key(channel_id)
            current_provider = self.llm.get_provider(current_key)

            if model is None:
                label = current_provider["label"] if current_provider else "not set"
                await interaction.response.send_message(
                    f"Current model: `{label}`",
                    ephemeral=True,
                )
                return

            if model not in config.LLM_PROVIDER_MAP:
                await interaction.response.send_message(
                    f"`{model}` is not available.",
                    ephemeral=True,
                )
                return

            self.channel_model_keys[channel_id] = model
            provider = config.LLM_PROVIDER_MAP[model]
            await interaction.response.send_message(
                f"Updated this channel to `{provider['label']}`.",
                ephemeral=True,
            )

        @model_command.autocomplete("model")
        async def model_autocomplete(
            interaction: discord.Interaction,
            current: str,
        ) -> list[app_commands.Choice[str]]:
            del interaction
            return [
                app_commands.Choice(name=p["label"], value=p["key"])
                for p in config.LLM_PROVIDERS
                if current.lower() in p["label"].lower() or current.lower() in p["key"]
            ][:25]

        @self.tree.command(name="search", description="Search external information with sources.")
        @app_commands.describe(query="What to search")
        async def search(interaction: discord.Interaction, query: str):
            if not self._is_allowed_user(interaction.user.id):
                await interaction.response.send_message("This command is restricted.", ephemeral=True)
                return

            await interaction.response.defer(thinking=True, ephemeral=True)
            results = await self.search_service.search(query)
            if not results:
                await interaction.followup.send("No search results found.", ephemeral=True)
                return
            text = await self._build_search_response(query=query, results=results)
            await interaction.followup.send(text, ephemeral=True)

    def _is_allowed_user(self, user_id: int) -> bool:
        return not config.ALLOWED_USER_ID or user_id == config.ALLOWED_USER_ID

    def _get_channel_model_key(self, channel_id: int | None) -> str:
        if channel_id and channel_id in self.channel_model_keys:
            return self.channel_model_keys[channel_id]
        return config.DEFAULT_MODEL_KEY

    async def _build_search_response(self, *, query: str, results: list[dict]) -> str:
        source_lines = []
        formatted_results = []
        for index, item in enumerate(results, start=1):
            formatted_results.append(
                f"[{index}] {item['title']}\nURL: {item['url']}\nSnippet: {item['snippet']}"
            )
            source_lines.append(f"[{index}] {item['title']} - {item['url']}")

        prompt = [
            {
                "role": "user",
                "content": (
                    "Summarize the search results in Japanese. "
                    "Do not assert facts that are not present in the results. "
                    "Use citations like [1], [2] when useful.\n\n"
                    f"Query:\n{query}\n\n"
                    f"Results:\n{chr(10).join(formatted_results)}"
                ),
            }
        ]
        summary_text = await self.llm.chat_completion(
            prompt,
            provider_key=config.DEFAULT_MODEL_KEY,
        )
        return f"{summary_text}\n\nSources:\n" + "\n".join(source_lines)

    async def on_ready(self):
        logger.info("Companion ready: %s (ID: %s)", self.user, self.user.id)
        logger.info("Data dir: %s", config.DATA_DIR)
        logger.info("Character file: %s", config.CHARACTER_FILE)

        if config.LLM_PROVIDERS:
            names = [f"{p['key']}={p['label']}" for p in config.LLM_PROVIDERS]
            logger.info("Available providers: %s", ", ".join(names))
            logger.info("Default provider: %s", config.DEFAULT_MODEL_KEY or "none")
        else:
            logger.error("No LLM providers configured.")

        if config.STARTUP_MESSAGE and config.ALLOWED_CHANNEL_ID:
            try:
                channel = self.get_channel(config.ALLOWED_CHANNEL_ID)
                if not channel:
                    channel = await self.fetch_channel(config.ALLOWED_CHANNEL_ID)
                await channel.send(config.STARTUP_MESSAGE)
            except Exception as exc:
                logger.warning("Failed to send startup message: %s", exc)

    async def on_message(self, message: discord.Message):
        if message.author.bot:
            return
        if not self._is_active_channel(message.channel):
            return
        if not self._is_allowed_user(message.author.id):
            return
        if message.mentions:
            other_bot_mentioned = any(
                user.bot and self.user and user.id != self.user.id for user in message.mentions
            )
            if other_bot_mentioned:
                return

        if config.ENABLE_LOGGING:
            self.log_collector.append(message)

        channel_id = message.channel.id
        self.memory[channel_id].append({"role": "user", "content": message.content})
        if len(self.memory[channel_id]) > self._max_memory_size:
            self.memory[channel_id] = self.memory[channel_id][-self._max_memory_size :]

        provider_key = self._get_channel_model_key(channel_id)
        provider = self.llm.get_provider(provider_key)
        logger.info(
            "message channel=%s model=%s user=%s",
            channel_id,
            provider["label"] if provider else provider_key,
            message.author.display_name,
        )

        async with message.channel.typing():
            summary_context = ""
            if config.ENABLE_SUMMARY_CONTEXT:
                summary_context = await self.summarizer.refresh_if_needed(
                    channel_id=channel_id,
                    provider_key=provider_key,
                )

            prompt = self.prompt_builder.build(
                self.memory[channel_id],
                max_turns=config.MEMORY_TURNS,
                context_label=self._get_context_label(message.channel),
                summary_context=summary_context,
            )
            response_text = await self.llm.chat_completion(prompt, provider_key=provider_key)

        if response_text:
            for chunk in self._split_message(response_text):
                await message.channel.send(chunk)
            self.memory[channel_id].append({"role": "assistant", "content": response_text})
            if config.ENABLE_LOGGING:
                self.log_collector.append_bot_response(
                    channel=message.channel,
                    bot_user=self.user,
                    content=response_text,
                )

    @staticmethod
    def _split_message(text: str, limit: int = 2000) -> list[str]:
        if len(text) <= limit:
            return [text]

        chunks = []
        while text:
            if len(text) <= limit:
                chunks.append(text)
                break
            split_pos = text.rfind("\n", 0, limit)
            if split_pos == -1:
                split_pos = limit
            chunks.append(text[:split_pos])
            text = text[split_pos:].lstrip("\n")
        return chunks
