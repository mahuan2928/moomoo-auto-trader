"""Simple risk checks for position sizing and stop levels."""

from __future__ import annotations

from dataclasses import dataclass

from ..config import Settings
from ..strategy import StrategyDecision


@dataclass
class RiskCheckResult:
    allowed: bool
    reason: str = ""


class RiskManager:
    def __init__(self, settings: Settings) -> None:
        self.settings = settings

    def check(self, decision: StrategyDecision, current_exposure: float) -> RiskCheckResult:
        if decision.action == "HOLD":
            return RiskCheckResult(True, "hold")
        if decision.size > self.settings.risk.max_single_position:
            return RiskCheckResult(False, "size exceeds single-position limit")
        projected = current_exposure + decision.size
        if projected > self.settings.risk.max_gross_exposure:
            return RiskCheckResult(False, "exceeds gross exposure")
        return RiskCheckResult(True, "pass")
