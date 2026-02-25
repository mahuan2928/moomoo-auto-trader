"""Typer CLI entrypoint."""

from __future__ import annotations

import typer

from ..config import get_settings
from ..core import TradingOrchestrator
from ..utils.logging import configure_logging

app = typer.Typer(help="Moomoo Auto Trader CLI")


@app.callback()
def main(log_level: str = typer.Option("INFO", help="Python logging level")) -> None:
    configure_logging(log_level)


@app.command()
def run_once(
    tickers: str = typer.Option(..., help="Comma-separated tickers to evaluate"),
) -> None:
    settings = get_settings()
    orchestrator = TradingOrchestrator(settings)
    orchestrator.run_once([t.strip().upper() for t in tickers.split(",") if t.strip()])


@app.command()
def show_config() -> None:
    settings = get_settings()
    typer.echo(settings.model_dump_json(indent=2))


if __name__ == "__main__":
    app()
