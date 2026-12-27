"""Rich terminal rendering for the PokeCard CLI."""

from __future__ import annotations

from pathlib import Path

from rich.console import Console
from rich.panel import Panel
from rich.table import Table
from rich.text import Text

from pokecard.domain.models import PokemonCard


def _join_detail(parts: list[str]) -> str:
    return "  ·  ".join(part for part in parts if part)


class ConsoleRenderer:
    """Renders cards, errors and hints with Rich."""

    def __init__(self, console: Console, error_console: Console) -> None:
        self._console = console
        self._error_console = error_console

    @property
    def console(self) -> Console:
        """The main output console, used for interactive prompts."""
        return self._console

    def banner(self) -> None:
        """Print the application banner."""
        subtitle = Text("Draw a random Pokemon TCG card", style="dim")
        self._console.print(
            Panel(
                subtitle,
                title="[bold #ffcb05]PokéCard[/]",
                border_style="#ffcb05",
                padding=(0, 2),
            )
        )

    def render_card(self, card: PokemonCard) -> None:
        """Print the card details in a bordered panel."""
        details = Table.grid(padding=(0, 2))
        details.add_column(justify="left")

        title = Text(card.name, style="bold #ffcb05")
        if card.hp:
            title.append(f"   HP {card.hp}", style="bold #ff5f5f")
        details.add_row(title)

        facts = _join_detail(
            [
                card.supertype or "",
                "/".join(card.subtypes),
                "/".join(card.types),
                card.rarity or "",
            ]
        )
        if facts:
            details.add_row(Text(facts, style="cyan"))

        set_parts: list[str] = []
        if card.set is not None:
            set_label = card.set.name
            if card.set.series:
                set_label += f" ({card.set.series})"
            set_parts.append(f"Set: {set_label}")
        if card.artist:
            set_parts.append(f"Illus. {card.artist}")
        if set_parts:
            details.add_row(Text("  ·  ".join(set_parts), style="dim"))

        if card.attacks:
            details.add_row("")
            for attack in card.attacks:
                attack_line = Text("  ", style="dim")
                attack_line.append(attack.name, style="bold white")
                if attack.cost:
                    attack_line.append(f"  [{' + '.join(attack.cost)}]", style="yellow")
                if attack.damage:
                    attack_line.append(f"  {attack.damage}", style="bold #ff5f5f")
                details.add_row(attack_line)
                if attack.text:
                    details.add_row(Text(f"  {attack.text}", style="dim"))

        self._console.print(Panel(details, border_style="cyan", padding=(1, 2)))

    def print_saved(self, path: Path) -> None:
        """Print where the image was saved."""
        self._console.print(f"[bold green]Saved card image:[/] [bold]{path}[/]")

    def print_opened(self, path: Path) -> None:
        """Print that the image was opened."""
        self._console.print(f"[green]Opened[/] [bold]{path}[/] [green]in the image viewer.[/]")

    def print_error(self, message: str) -> None:
        """Print an error message to the error console."""
        self._error_console.print(f"[bold red]Error:[/] {message}")
