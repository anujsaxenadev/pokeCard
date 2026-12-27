"""Command line interface for PokeCard."""

from __future__ import annotations

import argparse
from collections.abc import Sequence
from dataclasses import dataclass
from pathlib import Path

from rich.console import Console
from rich.prompt import Prompt

from pokecard import __version__
from pokecard.container import build_dependencies
from pokecard.domain.errors import PokeCardError
from pokecard.domain.ports import ImageDownloader, ImageOpener
from pokecard.domain.services import CardDrawService
from pokecard.presentation.renderer import ConsoleRenderer

EXAMPLE_COMMANDS = """examples:
  pokecard pikachu
  pokecard charizard --open
  pokecard "Mr. Mime" --out my-cards
"""


@dataclass(frozen=True, slots=True)
class AppDependencies:
    """Dependencies required to run one CLI command."""

    service: CardDrawService
    downloader: ImageDownloader
    opener: ImageOpener
    renderer: ConsoleRenderer


def build_parser() -> argparse.ArgumentParser:
    """Create the argument parser for the CLI."""
    parser = argparse.ArgumentParser(
        prog="pokecard",
        description="Draw a random Pokemon Trading Card Game card.",
        epilog=EXAMPLE_COMMANDS,
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    parser.add_argument(
        "pokemon",
        nargs="?",
        help="Pokemon name, for example pikachu (prompts when omitted)",
    )
    parser.add_argument(
        "--out",
        default="cards",
        metavar="DIR",
        help="directory for the downloaded card image (default: cards)",
    )
    parser.add_argument(
        "--open",
        action="store_true",
        help="open the saved card image in the system viewer",
    )
    parser.add_argument(
        "--version",
        action="version",
        version=f"%(prog)s {__version__}",
    )
    return parser


def safe_file_name(card_id: str) -> str:
    """Turn a card id into a safe file name."""
    cleaned = "".join(
        char if char.isalnum() or char in "-_." else "-" for char in card_id
    ).strip("-.")
    return cleaned or "card"


def run(
    args: argparse.Namespace,
    dependencies: AppDependencies,
    console: Console,
) -> int:
    """Execute the command described by parsed arguments."""
    renderer = dependencies.renderer
    renderer.banner()
    name: str | None = args.pokemon
    if name is None:
        try:
            name = Prompt.ask("Enter the Pokemon", console=console)
        except (EOFError, KeyboardInterrupt):
            renderer.print_error("Cancelled.")
            return 130

    try:
        card = dependencies.service.draw(name)
        renderer.render_card(card)
        destination = Path(args.out).expanduser() / f"{safe_file_name(card.id)}.png"
        saved_path = dependencies.downloader.download(card.image_large, destination)
        renderer.print_saved(saved_path)
        if args.open:
            dependencies.opener.open(saved_path)
            renderer.print_opened(saved_path)
    except PokeCardError as exc:
        renderer.print_error(str(exc))
        return 1
    return 0


def main(
    argv: Sequence[str] | None = None,
    *,
    dependencies: AppDependencies | None = None,
    console: Console | None = None,
    error_console: Console | None = None,
) -> int:
    """Entry point for the ``pokecard`` command."""
    parser = build_parser()
    args = parser.parse_args(argv)

    out_console = console or Console()
    err_console = error_console or Console(stderr=True)
    if dependencies is None:
        service, downloader, opener, renderer = build_dependencies(
            out_console, err_console
        )
        dependencies = AppDependencies(
            service=service,
            downloader=downloader,
            opener=opener,
            renderer=renderer,
        )
    return run(args, dependencies, out_console)
