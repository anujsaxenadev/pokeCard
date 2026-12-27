"""Composition root that wires adapters to the application service."""

from __future__ import annotations

import os

import requests
from rich.console import Console

from pokecard import __version__
from pokecard.domain.ports import CardSearchGateway, ImageDownloader, ImageOpener
from pokecard.domain.services import CardDrawService
from pokecard.infrastructure.image_store import RequestsImageDownloader
from pokecard.infrastructure.opener import SystemImageOpener
from pokecard.infrastructure.pokemontcg_client import PokemonTcgClient
from pokecard.presentation.renderer import ConsoleRenderer


def build_session(api_key: str | None) -> requests.Session:
    """Create the shared HTTP session with polite default headers."""
    session = requests.Session()
    headers = {
        "User-Agent": f"pokecard/{__version__}",
        "Accept": "application/json",
    }
    if api_key:
        headers["X-Api-Key"] = api_key
    session.headers.update(headers)
    return session


def build_gateway(session: requests.Session, api_key: str | None) -> CardSearchGateway:
    """Create the card search gateway."""
    return PokemonTcgClient(session, api_key=api_key)


def build_downloader(session: requests.Session) -> ImageDownloader:
    """Create the image downloader."""
    return RequestsImageDownloader(session)


def build_opener() -> ImageOpener:
    """Create the system image opener."""
    return SystemImageOpener()


def build_service(gateway: CardSearchGateway) -> CardDrawService:
    """Create the card draw service."""
    return CardDrawService(gateway)


def build_dependencies(
    console: Console,
    error_console: Console,
    *,
    api_key: str | None = None,
) -> tuple[CardDrawService, ImageDownloader, ImageOpener, ConsoleRenderer]:
    """Wire all dependencies for one CLI run."""
    resolved_key = api_key or os.environ.get("POKEMONTCG_API_KEY") or None
    session = build_session(resolved_key)
    gateway = build_gateway(session, resolved_key)
    service = build_service(gateway)
    downloader = build_downloader(session)
    opener = build_opener()
    renderer = ConsoleRenderer(console, error_console)
    return service, downloader, opener, renderer
