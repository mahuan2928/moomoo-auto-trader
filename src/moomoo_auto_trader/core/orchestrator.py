"""High-level orchestration loop."""

from __future__ import annotations

import logging
from typing import Dict, List

from ..config import Settings
from ..data import FutuClient
from ..execution import ExecutionEngine
from ..news import NewsPipeline
from ..risk import RiskManager
from ..strategy import StrategyEngine

logger = logging.getLogger(__name__)


class TradingOrchestrator:
    def __init__(self, settings: Settings) -> None:
        self.settings = settings
        self.client = FutuClient(
            host=settings.futu.host,
            port=settings.futu.port,
            market=settings.futu.default_market,
        )
        self.strategy = StrategyEngine(settings)
        self.news = NewsPipeline(settings)
        self.risk = RiskManager(settings)
        self.execution = ExecutionEngine(settings, self.client)
        self.current_exposure: float = 0.0

    def run_once(self, tickers: List[str]) -> None:
        news_items = self.news.collect()
        with self.client:
            for ticker in tickers:
                snapshot = self.client.get_snapshot(ticker)
                if not snapshot:
                    continue
                price = snapshot.get("last_price") or snapshot.get("last_price")
                moving_avg = snapshot.get("avg_price") or price
                decision = self.strategy.decide(
                    ticker=ticker,
                    price=price,
                    moving_avg=moving_avg,
                    news_items=[item for item in news_items if ticker in item.title],
                )
                risk = self.risk.check(decision, self.current_exposure)
                if not risk.allowed:
                    logger.warning("Risk blocked %s: %s", ticker, risk.reason)
                    continue
                order = self.execution.execute(decision, price)
                if order:
                    self.current_exposure += decision.size
                    logger.info("Order response: %s", order)
