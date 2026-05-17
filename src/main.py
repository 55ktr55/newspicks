import logging
import sys

from .filter import filter_articles
from .notifier import send_to_line
from .scraper import fetch_tech_news

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s — %(message)s",
    handlers=[logging.StreamHandler(sys.stdout)],
)
logger = logging.getLogger(__name__)


def main() -> None:
    logger.info("=== Weekly tech news digest starting ===")

    logger.info("Fetching NewsPicks technology genre...")
    articles = fetch_tech_news(max_articles=30)
    if not articles:
        logger.error("No articles fetched — aborting")
        sys.exit(1)

    logger.info("Filtering with Claude AI...")
    selected = filter_articles(articles, max_output=7)
    if not selected:
        logger.error("No articles passed the filter — aborting")
        sys.exit(1)

    logger.info("Sending to LINE Notify...")
    send_to_line(selected)

    logger.info("=== Done — sent %d articles ===", len(selected))


if __name__ == "__main__":
    main()
