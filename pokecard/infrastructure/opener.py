"""Opens a saved card image with the operating system viewer."""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path

from pokecard.domain.errors import ImageOpenError


class SystemImageOpener:
    """Opens files with the default viewer on macOS, Windows and Linux."""

    def open(self, path: Path) -> None:
        """Open ``path`` with the platform file handler."""
        if sys.platform == "darwin":
            command = ["open", str(path)]
        elif sys.platform.startswith("win"):
            command = ["cmd", "/c", "start", "", str(path)]
        else:
            command = ["xdg-open", str(path)]

        try:
            subprocess.run(command, check=True, timeout=15)
        except (OSError, subprocess.SubprocessError) as exc:
            raise ImageOpenError(
                f"Could not open {path} automatically. Open it manually instead."
            ) from exc
