import json
import logging
import os
from typing import List

import anthropic

from .scraper import Article

logger = logging.getLogger(__name__)

_SYSTEM_PROMPT = """\
あなたはニュース記事のキュレーターです。
ユーザーの関心分野に沿って、最も価値の高い記事を選びます。

ユーザーの関心分野:
- AI・機械学習（生成AI、LLM、深層学習、AI応用事例など）
- スタートアップ・ビジネス（資金調達、新興企業の動向、事業戦略、起業家など）

選定基準:
1. 上記の関心分野に直接関連している
2. 業界に大きなインパクトを与えそうな内容
3. ピック数が多い（多くの人が注目している）記事を優先
"""


def filter_articles(articles: List[Article], max_output: int = 7) -> List[Article]:
    if not articles:
        return []

    client = anthropic.Anthropic(api_key=os.environ["ANTHROPIC_API_KEY"])

    articles_json = json.dumps(
        [
            {
                "index": i,
                "title": a.title,
                "source": a.source,
                "picks": a.picks,
            }
            for i, a in enumerate(articles)
        ],
        ensure_ascii=False,
        indent=2,
    )

    response = client.messages.create(
        model="claude-sonnet-4-6",
        max_tokens=1024,
        system=[
            {
                "type": "text",
                "text": _SYSTEM_PROMPT,
                "cache_control": {"type": "ephemeral"},
            }
        ],
        messages=[
            {
                "role": "user",
                "content": (
                    f"以下の記事一覧から、ユーザーが最も興味を持ちそうな記事を最大{max_output}件選んでください。\n\n"
                    f"記事一覧:\n{articles_json}\n\n"
                    "応答はJSON形式のみで返してください（他のテキスト不要）:\n"
                    '{"selected": [{"index": 0, "reason": "選んだ理由を1〜2文で"}, ...]}'
                ),
            }
        ],
    )

    text = response.content[0].text.strip()
    start = text.find("{")
    end = text.rfind("}") + 1
    data = json.loads(text[start:end])

    result = []
    for item in data.get("selected", []):
        idx = item.get("index", -1)
        if 0 <= idx < len(articles):
            article = articles[idx]
            article.reason = item.get("reason", "")
            result.append(article)

    logger.info("Selected %d articles after filtering", len(result))
    return result
