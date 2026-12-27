"""Adapter for the pokemontcg.io v2 REST API."""

from __future__ import annotations

import time
from collections.abc import Callable, Mapping
from typing import Final

import requests

from pokecard.domain.errors import CardServiceUnavailableError
from pokecard.domain.models import CardAttack, CardSet, PokemonCard

DEFAULT_BASE_URL: Final = "https://api.pokemontcg.io/v2"
DEFAULT_USER_AGENT: Final = "pokecard/2.0"
RETRYABLE_STATUS_CODES: Final = frozenset({429, 500, 502, 503, 504})


def _as_mapping(value: object) -> dict[str, object] | None:
    if isinstance(value, dict):
        return {str(key): item for key, item in value.items()}
    return None


def _as_str(value: object) -> str | None:
    return value if isinstance(value, str) and value.strip() else None


def _as_str_tuple(value: object) -> tuple[str, ...]:
    if not isinstance(value, list):
        return ()
    return tuple(item for item in value if isinstance(item, str) and item)


def _as_int(value: object) -> int | None:
    if isinstance(value, bool):
        return None
    if isinstance(value, int):
        return value
    if isinstance(value, str) and value.isdigit():
        return int(value)
    return None


def _parse_attack(value: object) -> CardAttack | None:
    data = _as_mapping(value)
    if data is None:
        return None
    name = _as_str(data.get("name"))
    if name is None:
        return None
    return CardAttack(
        name=name,
        cost=_as_str_tuple(data.get("cost")),
        damage=_as_str(data.get("damage")) or "",
        text=_as_str(data.get("text")) or "",
    )


def _parse_set(value: object) -> CardSet | None:
    data = _as_mapping(value)
    if data is None:
        return None
    name = _as_str(data.get("name"))
    if name is None:
        return None
    return CardSet(
        name=name,
        series=_as_str(data.get("series")) or "",
        printed_total=_as_int(data.get("printedTotal")),
    )


def _parse_card(value: object) -> PokemonCard | None:
    data = _as_mapping(value)
    if data is None:
        return None

    card_id = _as_str(data.get("id"))
    name = _as_str(data.get("name"))
    images = _as_mapping(data.get("images"))
    if card_id is None or name is None or images is None:
        return None

    image_large = _as_str(images.get("large")) or _as_str(images.get("small"))
    image_small = _as_str(images.get("small")) or image_large
    if image_large is None or image_small is None:
        return None

    raw_attacks = data.get("attacks")
    attacks: list[CardAttack] = []
    if isinstance(raw_attacks, list):
        for raw_attack in raw_attacks:
            parsed_attack = _parse_attack(raw_attack)
            if parsed_attack is not None:
                attacks.append(parsed_attack)

    return PokemonCard(
        id=card_id,
        name=name,
        image_small=image_small,
        image_large=image_large,
        supertype=_as_str(data.get("supertype")),
        subtypes=_as_str_tuple(data.get("subtypes")),
        hp=_as_str(data.get("hp")),
        types=_as_str_tuple(data.get("types")),
        rarity=_as_str(data.get("rarity")),
        artist=_as_str(data.get("artist")),
        set=_parse_set(data.get("set")),
        attacks=tuple(attacks),
    )


def build_name_query(name: str) -> str:
    """Build the pokemontcg.io query for a card name.

    Simple single-word names stay unquoted. Names with spaces or
    punctuation use the documented quoted syntax.
    """
    if name.isascii() and name.isalnum():
        return f"name:{name}"
    escaped = name.replace("\\", "\\\\").replace('"', '\\"')
    return f'name:"{escaped}"'


class PokemonTcgClient:
    """Searches cards on pokemontcg.io and maps JSON to domain models."""

    def __init__(
        self,
        session: requests.Session | None = None,
        *,
        base_url: str = DEFAULT_BASE_URL,
        timeout: float = 15.0,
        max_attempts: int = 5,
        page_size: int = 50,
        api_key: str | None = None,
        sleep: Callable[[float], None] = time.sleep,
    ) -> None:
        if max_attempts < 1:
            raise ValueError("max_attempts must be at least 1")
        self._session = session or requests.Session()
        self._base_url = base_url.rstrip("/")
        self._timeout = timeout
        self._max_attempts = max_attempts
        self._page_size = page_size
        self._api_key = api_key
        self._sleep = sleep

    def search_by_name(self, name: str) -> tuple[PokemonCard, ...]:
        """Return all cards that match ``name`` exactly."""
        url = f"{self._base_url}/cards"
        params: dict[str, str] = {
            "q": build_name_query(name.strip()),
            "pageSize": str(self._page_size),
        }
        headers: dict[str, str] = {"User-Agent": DEFAULT_USER_AGENT}
        if self._api_key:
            headers["X-Api-Key"] = self._api_key

        response = self._get_with_retry(url, params=params, headers=headers)
        return _parse_payload(response.json())

    def _get_with_retry(
        self,
        url: str,
        *,
        params: Mapping[str, str],
        headers: Mapping[str, str],
    ) -> requests.Response:
        last_error = "The card service did not respond."
        for attempt in range(1, self._max_attempts + 1):
            try:
                response = self._session.get(
                    url,
                    params=params,
                    headers=headers,
                    timeout=self._timeout,
                )
            except requests.RequestException as exc:
                last_error = f"Could not reach the card service: {exc}"
            else:
                if response.status_code == 200:
                    return response
                if response.status_code not in RETRYABLE_STATUS_CODES:
                    raise CardServiceUnavailableError(
                        "The card service rejected the request "
                        f"(HTTP {response.status_code})."
                    )
                last_error = (
                    "The card service is busy or unavailable "
                    f"(HTTP {response.status_code})."
                )

            if attempt < self._max_attempts:
                self._sleep(float(attempt))

        raise CardServiceUnavailableError(
            f"{last_error} Try again in a moment."
        )


def _parse_payload(payload: object) -> tuple[PokemonCard, ...]:
    data = _as_mapping(payload)
    if data is None:
        raise CardServiceUnavailableError(
            "The card service returned an unexpected response."
        )
    raw_cards = data.get("data")
    if not isinstance(raw_cards, list):
        raise CardServiceUnavailableError(
            "The card service returned an unexpected response."
        )
    cards: list[PokemonCard] = []
    for raw_card in raw_cards:
        card = _parse_card(raw_card)
        if card is not None:
            cards.append(card)
    return tuple(cards)
