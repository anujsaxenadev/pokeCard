from __future__ import annotations

from pathlib import Path
from typing import cast

import pytest
import requests

from pokecard.domain.errors import ImageDownloadError
from pokecard.infrastructure.image_store import RequestsImageDownloader


class FakeImageResponse:
    def __init__(self, status_code: int, content: bytes) -> None:
        self.status_code = status_code
        self.content = content


class FakeSession:
    def __init__(self, result: FakeImageResponse | Exception) -> None:
        self.result = result
        self.urls: list[str] = []

    def get(self, url: str, **kwargs: object) -> FakeImageResponse:
        self.urls.append(url)
        if isinstance(self.result, Exception):
            raise self.result
        return self.result


def fake_session(result: FakeImageResponse | Exception) -> tuple[FakeSession, requests.Session]:
    fake = FakeSession(result)
    return fake, cast(requests.Session, fake)


def test_download_writes_image_and_creates_directory(tmp_path: Path) -> None:
    fake, session = fake_session(FakeImageResponse(200, b"png-bytes"))
    downloader = RequestsImageDownloader(session)
    destination = tmp_path / "nested" / "base1-4.png"

    saved = downloader.download("https://images.pokemontcg.io/base1/4_hires.png", destination)

    assert saved == destination
    assert destination.read_bytes() == b"png-bytes"
    assert fake.urls == ["https://images.pokemontcg.io/base1/4_hires.png"]


def test_download_rejects_http_error(tmp_path: Path) -> None:
    _, session = fake_session(FakeImageResponse(404, b""))
    downloader = RequestsImageDownloader(session)

    with pytest.raises(ImageDownloadError, match="404"):
        downloader.download("https://example.test/card.png", tmp_path / "card.png")


def test_download_rejects_empty_body(tmp_path: Path) -> None:
    _, session = fake_session(FakeImageResponse(200, b""))
    downloader = RequestsImageDownloader(session)

    with pytest.raises(ImageDownloadError, match="empty"):
        downloader.download("https://example.test/card.png", tmp_path / "card.png")


def test_download_wraps_network_error(tmp_path: Path) -> None:
    _, session = fake_session(requests.Timeout("too slow"))
    downloader = RequestsImageDownloader(session)

    with pytest.raises(ImageDownloadError, match="Could not download"):
        downloader.download("https://example.test/card.png", tmp_path / "card.png")
