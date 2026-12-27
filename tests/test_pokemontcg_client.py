from __future__ import annotations

from typing import cast

import pytest
import requests

from pokecard.domain.errors import CardServiceUnavailableError
from pokecard.infrastructure.pokemontcg_client import PokemonTcgClient, build_name_query


class FakeResponse:
    def __init__(self, status_code: int, payload: object = None) -> None:
        self.status_code = status_code
        self._payload = payload

    def json(self) -> object:
        return self._payload


class FakeSession:
    def __init__(self, results: list[FakeResponse | Exception]) -> None:
        self.results = list(results)
        self.calls: list[tuple[str, dict[str, object]]] = []

    def get(self, url: str, **kwargs: object) -> FakeResponse:
        self.calls.append((url, kwargs))
        result = self.results.pop(0)
        if isinstance(result, Exception):
            raise result
        return result


def make_session(results: list[FakeResponse | Exception]) -> tuple[FakeSession, requests.Session]:
    fake = FakeSession(results)
    return fake, cast(requests.Session, fake)


def sample_payload() -> dict[str, object]:
    return {
        "data": [
            {
                "id": "base1-4",
                "name": "Charizard",
                "supertype": "Pokémon",
                "subtypes": ["Stage 2"],
                "hp": "120",
                "types": ["Fire"],
                "rarity": "Rare Holo",
                "artist": "Mitsuhiro Arita",
                "images": {
                    "small": "https://images.pokemontcg.io/base1/4.png",
                    "large": "https://images.pokemontcg.io/base1/4_hires.png",
                },
                "set": {"name": "Base", "series": "Base", "printedTotal": 102},
                "attacks": [
                    {
                        "name": "Fire Spin",
                        "cost": ["Fire", "Fire", "Fire", "Fire"],
                        "damage": "100",
                        "text": "Discard 2 Energy cards attached to Charizard.",
                    }
                ],
            },
            {"id": "broken-entry"},
            "not-a-card",
        ],
        "totalCount": 1,
    }


def test_search_maps_payload_and_sends_query_params() -> None:
    fake, session = make_session([FakeResponse(200, sample_payload())])
    sleeps: list[float] = []
    client = PokemonTcgClient(session, api_key="secret", sleep=sleeps.append)

    cards = client.search_by_name("charizard")

    assert len(cards) == 1
    card = cards[0]
    assert card.id == "base1-4"
    assert card.name == "Charizard"
    assert card.hp == "120"
    assert card.types == ("Fire",)
    assert card.set is not None and card.set.printed_total == 102
    assert card.attacks[0].name == "Fire Spin"
    assert card.attacks[0].cost == ("Fire", "Fire", "Fire", "Fire")
    assert card.image_large.endswith("4_hires.png")

    url, kwargs = fake.calls[0]
    assert url == "https://api.pokemontcg.io/v2/cards"
    params = kwargs["params"]
    assert isinstance(params, dict)
    assert params["q"] == "name:charizard"
    assert params["pageSize"] == "50"
    assert "select" not in params
    headers = kwargs["headers"]
    assert isinstance(headers, dict)
    assert headers["X-Api-Key"] == "secret"
    assert sleeps == []


def test_build_name_query_quotes_names_with_spaces_or_punctuation() -> None:
    assert build_name_query("pikachu") == "name:pikachu"
    assert build_name_query("Mr. Mime") == 'name:"Mr. Mime"'
    assert build_name_query('Farfetch"d') == 'name:"Farfetch\\"d"'


def test_search_returns_empty_tuple_when_data_is_empty() -> None:
    _, session = make_session([FakeResponse(200, {"data": []})])
    client = PokemonTcgClient(session)

    assert client.search_by_name("missingno") == ()


def test_search_retries_retryable_status_then_succeeds() -> None:
    fake, session = make_session(
        [
            FakeResponse(503),
            FakeResponse(502),
            FakeResponse(200, sample_payload()),
        ]
    )
    sleeps: list[float] = []
    client = PokemonTcgClient(session, max_attempts=3, sleep=sleeps.append)

    cards = client.search_by_name("charizard")

    assert len(cards) == 1
    assert len(fake.calls) == 3
    assert sleeps == [1.0, 2.0]


def test_search_fails_after_max_attempts() -> None:
    fake, session = make_session([FakeResponse(503), FakeResponse(503)])
    client = PokemonTcgClient(session, max_attempts=2, sleep=lambda _: None)

    with pytest.raises(CardServiceUnavailableError, match="503"):
        client.search_by_name("pikachu")
    assert len(fake.calls) == 2


def test_search_does_not_retry_client_errors() -> None:
    fake, session = make_session([FakeResponse(400)])
    client = PokemonTcgClient(session, sleep=lambda _: None)

    with pytest.raises(CardServiceUnavailableError, match="400"):
        client.search_by_name("pikachu")
    assert len(fake.calls) == 1


def test_search_retries_network_errors() -> None:
    _, session = make_session(
        [
            requests.ConnectionError("offline"),
            FakeResponse(200, sample_payload()),
        ]
    )
    sleeps: list[float] = []
    client = PokemonTcgClient(session, sleep=sleeps.append)

    cards = client.search_by_name("charizard")

    assert len(cards) == 1
    assert sleeps == [1.0]


def test_search_rejects_unexpected_payload() -> None:
    _, session = make_session([FakeResponse(200, ["unexpected"])])
    client = PokemonTcgClient(session)

    with pytest.raises(CardServiceUnavailableError, match="unexpected"):
        client.search_by_name("pikachu")


def test_client_requires_positive_attempts() -> None:
    with pytest.raises(ValueError, match="max_attempts"):
        PokemonTcgClient(max_attempts=0)
