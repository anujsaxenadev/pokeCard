"""Downloads card images to the local file system."""

from __future__ import annotations

from pathlib import Path

import requests

from pokecard.domain.errors import ImageDownloadError


class RequestsImageDownloader:
    """Downloads card images with a reusable HTTP session."""

    def __init__(
        self,
        session: requests.Session | None = None,
        *,
        timeout: float = 30.0,
    ) -> None:
        self._session = session or requests.Session()
        self._timeout = timeout

    def download(self, url: str, destination: Path) -> Path:
        """Download ``url`` and write the bytes to ``destination``."""
        try:
            response = self._session.get(
                url,
                headers={"User-Agent": "pokecard/2.0"},
                timeout=self._timeout,
            )
        except requests.RequestException as exc:
            raise ImageDownloadError(
                f"Could not download the card image: {exc}"
            ) from exc

        if response.status_code != 200:
            raise ImageDownloadError(
                "Could not download the card image "
                f"(HTTP {response.status_code})."
            )
        if not response.content:
            raise ImageDownloadError("The card image was empty.")

        try:
            destination.parent.mkdir(parents=True, exist_ok=True)
            destination.write_bytes(response.content)
        except OSError as exc:
            raise ImageDownloadError(
                f"Could not save the card image to {destination}: {exc}"
            ) from exc
        return destination
