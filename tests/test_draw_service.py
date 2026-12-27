from __future__ import annotations

from collections.abc import Sequence

import pytest

from pokecard.domain.errors import CardNotFoundError, InvalidQueryError
from pokecard.domain.models import PokemonCard
from pokecard.domain.services import CardDrawService
from tests.factories import make_card


class FakeGateway:
    def __init__(self, cards: Sequence[PokemonCard]) -> None:
        self.cards = tuple(cards)
        self.queries: list[str] = []

    def search_by_name(self, name: str) -> Sequence[PokemonCard]:
        self.queries.append(name)
        return self.cards


def test_draw_returns_card_and_trims_query() -> None:
    first = make_card(card_id="a", name="Pikachu")
    second = make_card(card_id="b", name="Pikachu")
    gateway = FakeGateway([first, second])
    service = CardDrawService(gateway, chooser=lambda cards: cards[-1])

    card = service.draw("  pikachu  ")

    assert card is second
    assert gateway.queries == ["pikachu"]


def test_draw_uses_random_choice_by_default() -> None:
    card = make_card()
    service = CardDrawService(FakeGateway([card]))

    assert service.draw("pikachu") is card


def test_draw_rejects_blank_name() -> None:
    gateway = FakeGateway([make_card()])
    service = CardDrawService(gateway)

    with pytest.raises(InvalidQueryError):
        service.draw("   ")

    assert gateway.queries == []


def test_draw_raises_when_no_cards_match() -> None:
    service = CardDrawService(FakeGateway([]))

    with pytest.raises(CardNotFoundError, match="missingno"):
        service.draw("missingno")
