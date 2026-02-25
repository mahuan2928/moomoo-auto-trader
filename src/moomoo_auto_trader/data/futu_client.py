"""Wrapper around Futu Open API."""

from __future__ import annotations

import contextlib
import logging
from dataclasses import dataclass
from typing import Iterable, List, Optional

try:
    from futu import OpenQuoteContext, OpenTradeContext, RET_OK
except ImportError:  # pragma: no cover
    OpenQuoteContext = OpenTradeContext = object  # type: ignore
    RET_OK = 0


logger = logging.getLogger(__name__)


@dataclass
class QuoteSubscription:
    ticker: str
    market: str = "US"
    sub_type: str = "QUOTE"


class FutuClient:
    """Lightweight lifecycle manager around the Futu SDK.

    The real SDK requires the OpenD gateway to be running locally.
    """

    def __init__(self, host: str, port: int, market: str = "US") -> None:
        self.host = host
        self.port = port
        self.market = market
        self.quote_ctx: Optional[OpenQuoteContext] = None
        self.trade_ctx: Optional[OpenTradeContext] = None

    def connect(self) -> None:
        logger.info("Connecting to OpenD at %s:%s", self.host, self.port)
        if OpenQuoteContext is object:
            raise RuntimeError("futu-api dependency missing. Install extras first.")
        self.quote_ctx = OpenQuoteContext(host=self.host, port=self.port)
        self.trade_ctx = OpenTradeContext(host=self.host, port=self.port)

    def disconnect(self) -> None:
        for ctx in (self.quote_ctx, self.trade_ctx):
            with contextlib.suppress(Exception):
                if ctx is not None:
                    ctx.close()
        self.quote_ctx = None
        self.trade_ctx = None

    def __enter__(self) -> "FutuClient":
        self.connect()
        return self

    def __exit__(self, exc_type, exc, tb) -> None:
        self.disconnect()

    def subscribe_quotes(self, subs: Iterable[QuoteSubscription]) -> None:
        if not self.quote_ctx:
            raise RuntimeError("Quote context not initialized")
        for sub in subs:
            ret, data = self.quote_ctx.subscribe(
                [f"{sub.market}.{sub.ticker}"], sub_type=sub.sub_type
            )
            if ret != RET_OK:
                logger.warning("Subscription failed for %s: %s", sub.ticker, data)

    def get_snapshot(self, ticker: str) -> Optional[dict]:
        if not self.quote_ctx:
            raise RuntimeError("Quote context not initialized")
        ret, data = self.quote_ctx.get_stock_quote([f"{self.market}.{ticker}"])
        if ret != RET_OK:
            logger.error("Snapshot fetch failed for %s: %s", ticker, data)
            return None
        return data.to_dict('records')[0]

    def place_order(
        self,
        ticker: str,
        qty: int,
        price: float,
        trade_side: str,
        trd_env: str = "SIMULATE",
        remark: str | None = None,
    ) -> Optional[dict]:
        if not self.trade_ctx:
            raise RuntimeError("Trade context not initialized")
        ret, data = self.trade_ctx.place_order(
            price=price,
            qty=qty,
            strcode=f"{self.market}.{ticker}",
            trd_side=trade_side,
            trd_env=trd_env,
            remark=remark or "auto",
        )
        if ret != RET_OK:
            logger.error("Order failed: %s", data)
            return None
        return data.to_dict('records')[0]
