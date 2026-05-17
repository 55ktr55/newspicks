import logging
import os
from typing import List

import requests

from .scraper import Article

logger = logging.getLogger(__name__)

LINE_NOTIFY_URL = "https://notify-api.line.me/api/notify"
# LINE Notify の1リクエストあたりのメッセージ上限
_MAX_CHARS = 950


def _post(token: str, message: str) -> None:
    resp = requests.post(
        LINE_NOTIFY_URL,
        headers={"Authorization": f"Bearer {token}"},
        data={"message": message},
        timeout=10,
    )
    resp.raise_for_status()
    logger.info("LINE Notify sent (status=%d)", resp.status_code)


def send_to_line(articles: List[Article]) -> None:
    token = os.environ["LINE_NOTIFY_TOKEN"]

    header = (
        "\n📰 今週のテクノロジーニュース\n"
        "（AI・スタートアップ特集）\n"
        "━━━━━━━━━━━━━━━━━━"
    )
    _post(token, header)

    for i, article in enumerate(articles, 1):
        lines = [f"\n【{i}/{len(articles)}】{article.title}"]
        if article.source:
            lines.append(f"📌 {article.source}")
        if article.picks > 0:
            lines.append(f"👥 {article.picks:,} picks")
        if article.reason:
            lines.append(f"💡 {article.reason}")
        lines.append(f"🔗 {article.url}")

        message = "\n".join(lines)
        # 長すぎる場合は理由を省略して再構成
        if len(message) > _MAX_CHARS:
            lines_short = [f"\n【{i}/{len(articles)}】{article.title}"]
            if article.picks > 0:
                lines_short.append(f"👥 {article.picks:,} picks")
            lines_short.append(f"🔗 {article.url}")
            message = "\n".join(lines_short)

        _post(token, message)
