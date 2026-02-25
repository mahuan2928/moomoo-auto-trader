"""LLM-based news analyzers."""

from __future__ import annotations

import json
import logging
import os
from typing import Any, Dict, Optional, TYPE_CHECKING

from openai import OpenAI

from ..config import Settings

if TYPE_CHECKING:  # pragma: no cover
    from .pipeline import NewsItem

logger = logging.getLogger(__name__)


class OpenAINewsAnalyzer:
    """Uses OpenAI's Responses API to extract policy topics + impact signals."""

    def __init__(self, settings: Settings) -> None:
        self.settings = settings
        api_key = os.getenv(settings.openai.api_key_env)
        if not api_key:
            raise ValueError(
                f"OpenAI API key missing. Set env var {settings.openai.api_key_env}."
            )
        self.client = OpenAI(api_key=api_key)

    def analyze(self, item: NewsItem) -> Optional[Dict[str, Any]]:
        prompt = (
            "You are a macro/news analyst assisting an automated trader. "
            "Given the following headline and summary, identify affected tickers, "
            "policy themes, and the directional impact (bullish/bearish/neutral)."
        )
        content = {
            "headline": item.title,
            "summary": item.summary,
            "published": item.published.isoformat(),
            "source": item.source,
        }
        schema = {
            "name": "NewsImpact",
            "schema": {
                "type": "object",
                "properties": {
                    "impact_score": {"type": "number"},
                    "direction": {"type": "string", "enum": ["bullish", "bearish", "neutral"]},
                    "confidence": {"type": "number"},
                    "policy_topics": {"type": "array", "items": {"type": "string"}},
                    "thesis": {"type": "string"},
                },
                "required": ["impact_score", "direction", "confidence", "policy_topics", "thesis"],
                "additionalProperties": True,
            },
        }
        try:
            response = self.client.responses.create(
                model=self.settings.openai.model,
                temperature=self.settings.openai.temperature,
                max_output_tokens=self.settings.openai.max_output_tokens,
                input=[
                    {"role": "system", "content": prompt},
                    {"role": "user", "content": json.dumps(content)},
                ],
                response_format={"type": "json_schema", "json_schema": schema},
            )
            payload = response.output[0].content[0].text  # type: ignore[attr-defined]
            return json.loads(payload)
        except Exception:  # pragma: no cover
            logger.exception("OpenAI analysis failed for %s", item.title)
            return None
