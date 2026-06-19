"""
config_manager.py
Handles reading and writing alias configuration to config.json.
Single Responsibility: persistence only, no UI or subprocess logic.
"""
import json
from pathlib import Path
from typing import Any

DEFAULT_CONFIG_PATH = Path("config.json")


class ConfigManager:
    """Manages alias configuration persistence in a JSON file."""

    def __init__(self, config_path: Path = DEFAULT_CONFIG_PATH) -> None:
        self._path = config_path
        self._data: dict = {}
        self.load()

    # ------------------------------------------------------------------ #
    #  Public API                                                          #
    # ------------------------------------------------------------------ #

    def load(self) -> dict:
        """Load configuration from disk. Returns the current data dict."""
        try:
            if self._path.exists():
                with open(self._path, "r", encoding="utf-8") as fh:
                    self._data = json.load(fh)
        except (json.JSONDecodeError, OSError):
            self._data = {}
        return self._data

    def get(self, key: str, default: Any = None) -> Any:
        """Get a top-level config value."""
        return self._data.get(key, default)

    # ------------------------------------------------------------------ #
    #  Alias management                                                    #
    # ------------------------------------------------------------------ #

    def get_aliases(self) -> list[dict]:
        """Return the list of saved alias objects."""
        return self._data.get("aliases", [])

    def get_alias(self, alias_name: str) -> dict | None:
        """Return a single alias dict by name, or None."""
        return next(
            (a for a in self.get_aliases() if a.get("alias") == alias_name), None
        )

    def save_alias(self, alias_data: dict) -> None:
        """Insert or update an alias entry and persist to disk."""
        aliases = self.get_aliases()
        for i, existing in enumerate(aliases):
            if existing.get("alias") == alias_data["alias"]:
                aliases[i] = alias_data
                break
        else:
            aliases.append(alias_data)
        self._data["aliases"] = aliases
        self._persist()

    def delete_alias(self, alias_name: str) -> None:
        """Remove an alias by name and persist."""
        self._data["aliases"] = [
            a for a in self.get_aliases() if a.get("alias") != alias_name
        ]
        # Clear active alias if it was the deleted one
        if self.get_active_alias() == alias_name:
            self._data["active_alias"] = ""
        self._persist()

    # ------------------------------------------------------------------ #
    #  Active alias tracking                                               #
    # ------------------------------------------------------------------ #

    def get_active_alias(self) -> str:
        """Return the name of the currently active alias."""
        return self._data.get("active_alias", "")

    def set_active_alias(self, alias_name: str) -> None:
        """Set the active alias and persist."""
        self._data["active_alias"] = alias_name
        self._persist()

    # ------------------------------------------------------------------ #
    #  Internal                                                            #
    # ------------------------------------------------------------------ #

    def _persist(self) -> None:
        """Write current state to disk atomically."""
        with open(self._path, "w", encoding="utf-8") as fh:
            json.dump(self._data, fh, indent=2, ensure_ascii=False)
