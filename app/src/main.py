"""Entry point for the Discord AI companion."""

from __future__ import annotations

import logging

import config
from companion_bot import CompanionBot


def main() -> None:
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s [%(name)s] %(levelname)s: %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
    )
    logger = logging.getLogger(__name__)

    if not config.DISCORD_TOKEN:
        logger.error("DISCORD_TOKEN is not configured.")
        return

    if not config.CHARACTER_FILE.exists():
        logger.warning("Character file does not exist: %s", config.CHARACTER_FILE)

    if not config.LLM_PROVIDERS:
        logger.warning("No LLM provider is configured.")

    logger.info("Starting Discord AI companion...")
    logger.info("Active channel: %s", config.ALLOWED_CHANNEL_ID or "all channels")
    logger.info("Allowed user: %s", config.ALLOWED_USER_ID or "all users")
    logger.info("Default model: %s", config.DEFAULT_MODEL_KEY or "not set")
    logger.info("Memory turns: %s", config.MEMORY_TURNS)
    logger.info("Logging enabled: %s", config.ENABLE_LOGGING)
    logger.info("Summary context enabled: %s", config.ENABLE_SUMMARY_CONTEXT)

    bot = CompanionBot()
    bot.run(config.DISCORD_TOKEN)


if __name__ == "__main__":
    main()
