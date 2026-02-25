"""Order execution logic."""

from __future__ import annotations

import logging
from typing import Optional

from ..config import Settings
from ..data import FutuClient
from ..strategy import StrategyDecision

logger = logging.getLogger(__name__)


class ExecutionEngine:
    def __init__(self, settings: Settings, client: FutuClient) -> None:
        self.settings = settings
        self.client = client

    def execute(self, decision: StrategyDecision, price: float) -> Optional[dict]:
        if decision.action == "HOLD":
            logger.info("Skipping HOLD decision for %s", decision.ticker)
            return None
        qty = max(int(decision.size // price), 1)
        side = "BUY" if decision.action == "BUY" else "SELL"
        env = "REAL" if self.settings.futu.enable_trading else "SIMULATE"
        logger.info("Placing %s %s x%s @ %.2f (%s)", side, decision.ticker, qty, price, env)
        return self.client.place_order(
            ticker=decision.ticker,
            qty=qty,
            price=price,
            trade_side=side,
            trd_env=env,
            remark=decision.reason,
        )
