import logging
import sys

from config.settings import settings
from bot.client import LunaBot


def setup_logging() -> None:
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
        handlers=[logging.StreamHandler(sys.stdout)],
    )


def main() -> None:
    setup_logging()
    logger = logging.getLogger(__name__)

    if not settings.discord_token:
        logger.error("DISCORD_TOKEN not set. Copy .env.example to .env and fill it in.")
        sys.exit(1)

    bot = LunaBot()
    bot.run(settings.discord_token, log_handler=None)


if __name__ == "__main__":
    main()
