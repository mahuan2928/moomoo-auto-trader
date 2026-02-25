"""Composable news ingestion + NLP sentiment pipeline."""

from __future__ import annotations

import logging
from dataclasses import dataclass
from datetime import datetime
from typing import Iterable, List, Optional

import feedparser
from textblob import TextBlob

from ..config import Settings
from .analyzers import OpenAINewsAnalyzer

logger = logging.getLogger(__name__)


@dataclass
class NewsItem:
    source: str
    title: str
    summary: str
    published: datetime
    url: str
    sentiment: float | None = None
    policy_tags: List[str] | None = None
    impact_score: float | None = None
    direction: Optional[str] = None
    confidence: float | None = None
    thesis: Optional[str] = None


class NewsPipeline:
    """Minimal pipeline that can be extended with LLM-powered analysis later."""

    def __init__(self, settings: Settings) -> None:
        self.settings = settings
        self.analyzer: Optional[OpenAINewsAnalyzer] = None
        if settings.openai.enabled:
            try:
                self.analyzer = OpenAINewsAnalyzer(settings)
            except Exception as exc:  # pragma: no cover
                logger.warning("Disabling OpenAI analyzer: %s", exc)

    def fetch_feed(self, feed_url: str, source: str) -> Iterable[NewsItem]:
        parsed = feedparser.parse(feed_url)
        for entry in parsed.entries:
            published = datetime(*entry.published_parsed[:6]) if entry.get("published_parsed") else datetime.utcnow()
            yield NewsItem(
                source=source,
                title=entry.get("title", ""),
                summary=entry.get("summary", ""),
                published=published,
                url=entry.get("link", ""),
            )

    @staticmethod
    def run_sentiment(text: str) -> float:
        return TextBlob(text).sentiment.polarity

    def enrich(self, item: NewsItem) -> NewsItem:
        text = f"{item.title}\n{item.summary}"
        item.sentiment = self.run_sentiment(text)
        item.policy_tags = item.policy_tags or []
        if self.analyzer:
            analysis = self.analyzer.analyze(item)
            if analysis:
                item.policy_tags = analysis.get("policy_topics", item.policy_tags)
                item.impact_score = analysis.get("impact_score")
                item.direction = analysis.get("direction")
                item.confidence = analysis.get("confidence")
                item.thesis = analysis.get("thesis")
        return item

    def collect(self) -> List[NewsItem]:
        results: List[NewsItem] = []
        for source in self.settings.news.sources:
            if not source.enabled or not source.endpoint:
                continue
            try:
                for item in self.fetch_feed(source.endpoint, source.name):
                    results.append(self.enrich(item))
            except Exception as exc:  # pragma: no cover
                logger.exception("Failed to fetch %s: %s", source.name, exc)
        return results
