"""Ports (interfaces) that infrastructure adapters must implement."""

from __future__ import annotations

from pathlib import Path
from typing import Protocol, Sequence

from pokecard.domain.models import PokemonCard


class CardSearchGateway(Protocol):
    """Finds cards by Pokemon name."""

    def search_by_name(self, name: str) -> Sequence[PokemonCard]:
        """Return all cards whose name matches ``name``."""
        ...


class ImageDownloader(Protocol):
    """Downloads a card image to a local file."""

    def download(self, url: str, destination: Path) -> Path:
        """Download ``url`` and save it at ``destination``."""
        ...


class ImageOpener(Protocol):
    """Opens a local image with the system viewer."""

    def open(self, path: Path) -> None:
        """Open ``path`` with the default image viewer."""
        ...
