import os
import logging
from dataclasses import dataclass
from typing import List

from playwright.sync_api import sync_playwright, Page

logger = logging.getLogger(__name__)

LOGIN_URL = "https://newspicks.com/login"
TECH_GENRE_URL = "https://newspicks.com/genre/technology/"


@dataclass
class Article:
    title: str
    url: str
    source: str = ""
    picks: int = 0
    reason: str = ""


def _login(page: Page, email: str, password: str) -> None:
    page.goto(LOGIN_URL)
    page.wait_for_load_state("domcontentloaded")

    page.locator('input[type="email"], input[name="email"]').first.fill(email)
    page.locator('input[type="password"], input[name="password"]').first.fill(password)
    page.locator('button[type="submit"]').first.click()
    page.wait_for_load_state("networkidle", timeout=20000)

    if "login" in page.url:
        raise RuntimeError("Login failed — credentials may be incorrect")

    logger.info("Login successful")


def _extract_articles(page: Page, max_articles: int) -> List[Article]:
    page.wait_for_timeout(3000)

    raw = page.evaluate("""() => {
        const results = [];

        // Try common article container selectors
        const containerSelectors = [
            'article',
            '[class*="NewsCard"]',
            '[class*="newsCard"]',
            '[class*="news-card"]',
            'li[class*="News"]',
            'li[class*="news"]',
        ];

        let containers = [];
        for (const sel of containerSelectors) {
            containers = Array.from(document.querySelectorAll(sel));
            if (containers.length >= 3) break;
        }

        // Fallback: collect all article-like links
        if (containers.length < 3) {
            const seen = new Set();
            const links = Array.from(document.querySelectorAll('a[href*="/news/"]'));
            for (const link of links) {
                const url = link.href;
                if (seen.has(url)) continue;
                seen.add(url);

                const title = link.textContent.trim();
                if (title.length < 10) continue;

                results.push({ title, url, source: '', picks: 0 });
                if (results.length >= 30) break;
            }
            return results;
        }

        for (const c of containers) {
            const link = c.querySelector('a[href*="/news/"]');
            if (!link) continue;

            const url = link.href;
            const titleEl = c.querySelector('h2, h3, h4, [class*="title"], [class*="Title"]');
            const title = (titleEl || link).textContent.trim();

            const picksEl = c.querySelector('[class*="pick"], [class*="Pick"]');
            const picks = picksEl
                ? parseInt(picksEl.textContent.replace(/[^0-9]/g, '')) || 0
                : 0;

            const sourceEl = c.querySelector(
                '[class*="source"], [class*="Source"], [class*="media"], [class*="Media"]'
            );
            const source = sourceEl ? sourceEl.textContent.trim() : '';

            if (title && url) results.push({ title, url, source, picks });
            if (results.length >= 50) break;
        }

        return results;
    }""")

    articles = [
        Article(
            title=item["title"],
            url=item["url"],
            source=item.get("source", ""),
            picks=item.get("picks", 0),
        )
        for item in raw[:max_articles]
    ]
    logger.info("Extracted %d articles", len(articles))
    return articles


def fetch_tech_news(max_articles: int = 30) -> List[Article]:
    email = os.environ["NEWSPICKS_EMAIL"]
    password = os.environ["NEWSPICKS_PASSWORD"]

    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        context = browser.new_context(
            user_agent=(
                "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                "AppleWebKit/537.36 (KHTML, like Gecko) "
                "Chrome/124.0.0.0 Safari/537.36"
            ),
            viewport={"width": 1280, "height": 900},
            locale="ja-JP",
        )
        page = context.new_page()
        try:
            _login(page, email, password)

            page.goto(TECH_GENRE_URL)
            page.wait_for_load_state("networkidle", timeout=20000)

            # Scroll to trigger lazy-loaded articles
            for _ in range(4):
                page.evaluate("window.scrollBy(0, 2000)")
                page.wait_for_timeout(1200)

            return _extract_articles(page, max_articles)
        finally:
            browser.close()
