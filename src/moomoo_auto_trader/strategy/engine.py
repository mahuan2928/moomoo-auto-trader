"""Baseline strategy engine."""

from __future__ import annotations

import logging
from dataclasses import dataclass
from typing import List, Optional

from ..config import Settings
from ..news import NewsItem

logger = logging.getLogger(__name__)


@dataclass
class StrategyDecision:
    ticker: str
    action: str  # BUY / SELL / HOLD
    size: float
    confidence: float
    reason: str


class StrategyEngine:
    def __init__(self, settings: Settings) -> None:
        self.settings = settings

    def score_news(self, ticker: str, news_items: List[NewsItem]) -> float:
        if not news_items:
            return 0.0
        sentiments = [item.sentiment or 0.0 for item in news_items if ticker in item.title]
        if not sentiments:
            return 0.0
        score = sum(sentiments) / len(sentiments)
        logger.debug("news score %s: %s", ticker, score)
        return score

    def technical_signal(self, ticker: str, price: float, moving_avg: float) -> float:
        if moving_avg == 0:
            return 0.0
        diff = (price - moving_avg) / moving_avg
        return diff

    def decide(
        self,
        ticker: str,
        price: float,
        moving_avg: float,
        news_items: List[NewsItem],
    ) -> StrategyDecision:
        news_score = self.score_news(ticker, news_items)
        tech_score = self.technical_signal(ticker, price, moving_avg)
        total = (
            self.settings.strategy.sentiment_weight * news_score
            + self.settings.strategy.technical_weight * tech_score
        )
        action = "BUY" if total > 0 else "SELL" if total < 0 else "HOLD"
        size = self.settings.strategy.base_position_size * abs(total)
        logger.info(
            "decision %s: action=%s score=%.3f news=%.3f tech=%.3f",
            ticker,
            action,
            total,
            news_score,
            tech_score,
        )
        return StrategyDecision(
            ticker=ticker,
            action=action,
            size=size,
            confidence=abs(total),
            reason=f"news={news_score:.2f}, tech={tech_score:.2f}",
        )
