"""Immutable domain models for a Pokemon card."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class CardAttack:
    """One attack printed on a card."""

    name: str
    cost: tuple[str, ...] = ()
    damage: str = ""
    text: str = ""


@dataclass(frozen=True, slots=True)
class CardSet:
    """The expansion set a card belongs to."""

    name: str
    series: str = ""
    printed_total: int | None = None


@dataclass(frozen=True, slots=True)
class PokemonCard:
    """A single trading card returned by the card catalog."""

    id: str
    name: str
    image_small: str
    image_large: str
    supertype: str | None = None
    subtypes: tuple[str, ...] = ()
    hp: str | None = None
    types: tuple[str, ...] = ()
    rarity: str | None = None
    artist: str | None = None
    set: CardSet | None = None
    attacks: tuple[CardAttack, ...] = ()
