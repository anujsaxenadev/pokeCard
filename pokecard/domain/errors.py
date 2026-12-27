"""Domain-specific errors with user-facing messages."""

from __future__ import annotations


class PokeCardError(Exception):
    """Base class for all expected application errors."""


class InvalidQueryError(PokeCardError):
    """The user supplied an empty or invalid Pokemon name."""


class CardNotFoundError(PokeCardError):
    """No card matches the requested Pokemon name."""


class CardServiceUnavailableError(PokeCardError):
    """The card catalog could not be reached or returned an invalid response."""


class ImageDownloadError(PokeCardError):
    """The card image could not be downloaded."""


class ImageOpenError(PokeCardError):
    """The card image could not be opened in the system viewer."""
