"""Test data factories."""

from __future__ import annotations

from pokecard.domain.models import CardAttack, CardSet, PokemonCard


def make_card(
    *,
    card_id: str = "basep-1",
    name: str = "Pikachu",
    hp: str | None = "60",
) -> PokemonCard:
    """Create a sample card for tests."""
    return PokemonCard(
        id=card_id,
        name=name,
        image_small="https://images.pokemontcg.io/basep/1.png",
        image_large="https://images.pokemontcg.io/basep/1_hires.png",
        supertype="Pokémon",
        subtypes=("Basic",),
        hp=hp,
        types=("Lightning",),
        rarity="Common",
        artist="Mitsuhiro Arita",
        set=CardSet(name="Wizards Black Star Promos", series="Base", printed_total=53),
        attacks=(
            CardAttack(
                name="Thunder Shock",
                cost=("Lightning",),
                damage="10",
                text="Flip a coin. If heads, your opponent's Active Pokémon is now Paralyzed.",
            ),
        ),
    )
