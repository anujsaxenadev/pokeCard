"""Application service that draws one random card."""

from __future__ import annotations

import random
from collections.abc import Callable, Sequence

from pokecard.domain.errors import CardNotFoundError, InvalidQueryError
from pokecard.domain.models import PokemonCard
from pokecard.domain.ports import CardSearchGateway


class CardDrawService:
    """Picks one random card for a Pokemon name.

    The gateway and the random chooser are injected so the service stays
    independent of HTTP and of the global random module.
    """

    def __init__(
        self,
        gateway: CardSearchGateway,
        chooser: Callable[[Sequence[PokemonCard]], PokemonCard] = random.choice,
    ) -> None:
        self._gateway = gateway
        self._chooser = chooser

    def draw(self, pokemon_name: str) -> PokemonCard:
        """Return one random card matching ``pokemon_name``."""
        query = pokemon_name.strip()
        if not query:
            raise InvalidQueryError("Enter a Pokemon name to draw a card.")

        cards = self._gateway.search_by_name(query)
        if not cards:
            raise CardNotFoundError(
                f"No cards found for '{query}'. Check the spelling and try again."
            )
        return self._chooser(cards)
