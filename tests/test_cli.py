from __future__ import annotations

import io
from collections.abc import Sequence
from pathlib import Path

from rich.console import Console

from pokecard.domain.models import PokemonCard
from pokecard.domain.services import CardDrawService
from pokecard.presentation.cli import AppDependencies, main, safe_file_name
from pokecard.presentation.renderer import ConsoleRenderer
from tests.factories import make_card


class FakeGateway:
    def __init__(self, cards: Sequence[PokemonCard]) -> None:
        self.cards = tuple(cards)

    def search_by_name(self, name: str) -> Sequence[PokemonCard]:
        return self.cards


class FakeDownloader:
    def __init__(self) -> None:
        self.requests: list[tuple[str, Path]] = []

    def download(self, url: str, destination: Path) -> Path:
        self.requests.append((url, destination))
        return destination


class FakeOpener:
    def __init__(self) -> None:
        self.opened: list[Path] = []

    def open(self, path: Path) -> None:
        self.opened.append(path)


def make_dependencies(
    cards: Sequence[PokemonCard],
) -> tuple[AppDependencies, FakeDownloader, FakeOpener, Console, io.StringIO, io.StringIO]:
    out_buffer = io.StringIO()
    err_buffer = io.StringIO()
    console = Console(file=out_buffer, force_terminal=False, color_system=None, width=100)
    error_console = Console(
        file=err_buffer, force_terminal=False, color_system=None, width=100
    )
    downloader = FakeDownloader()
    opener = FakeOpener()
    dependencies = AppDependencies(
        service=CardDrawService(FakeGateway(cards)),
        downloader=downloader,
        opener=opener,
        renderer=ConsoleRenderer(console, error_console),
    )
    return dependencies, downloader, opener, console, out_buffer, err_buffer


def test_cli_draws_card_and_saves_image(tmp_path: Path) -> None:
    dependencies, downloader, opener, console, out, _ = make_dependencies([make_card()])

    code = main(
        ["pikachu", "--out", str(tmp_path)],
        dependencies=dependencies,
        console=console,
    )

    assert code == 0
    assert "Pikachu" in out.getvalue()
    assert "Thunder Shock" in out.getvalue()
    assert "Saved card image" in out.getvalue()
    assert downloader.requests == [
        ("https://images.pokemontcg.io/basep/1_hires.png", tmp_path / "basep-1.png")
    ]
    assert opener.opened == []


def test_cli_opens_image_when_requested(tmp_path: Path) -> None:
    dependencies, _, opener, console, _, _ = make_dependencies([make_card()])

    code = main(
        ["pikachu", "--open", "--out", str(tmp_path)],
        dependencies=dependencies,
        console=console,
    )

    assert code == 0
    assert opener.opened == [tmp_path / "basep-1.png"]


def test_cli_reports_unknown_pokemon(tmp_path: Path) -> None:
    dependencies, downloader, _, console, out, err = make_dependencies([])

    code = main(
        ["missingno", "--out", str(tmp_path)],
        dependencies=dependencies,
        console=console,
    )

    assert code == 1
    assert "No cards found for 'missingno'" in err.getvalue()
    assert "Saved card image" not in out.getvalue()
    assert downloader.requests == []


def test_cli_reports_empty_name(tmp_path: Path) -> None:
    dependencies, _, _, console, _, err = make_dependencies([make_card()])

    code = main(["   ", "--out", str(tmp_path)], dependencies=dependencies, console=console)

    assert code == 1
    assert "Enter a Pokemon name" in err.getvalue()


def test_safe_file_name() -> None:
    assert safe_file_name("base1-4") == "base1-4"
    assert safe_file_name("x/y z") == "x-y-z"
    assert safe_file_name("...") == "card"
