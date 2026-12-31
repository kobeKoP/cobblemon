"""Collects the strong rosters produced by optimise / league / selfplay runs (reports/*.json)."""
from __future__ import annotations

import json
from dataclasses import dataclass

from ..paths import ROOT


@dataclass
class SavedRoster:
    name: str
    names: list[str]
    source: str
    elo: float | None = None
    note: str = ""

    @property
    def key(self) -> tuple[str, ...]:
        return tuple(sorted(self.names))


def strong_rosters() -> list[SavedRoster]:
    """Newest reports first; duplicates (same Pokémon) keep the entry with an Elo rating."""
    found: dict[tuple, SavedRoster] = {}

    def add(r: SavedRoster):
        k = r.key
        if k not in found or (found[k].elo is None and r.elo is not None):
            found[k] = r

    for f in sorted((ROOT / "reports").glob("*.json"), reverse=True):
        try:
            data = json.loads(f.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            continue
        stamp = f.stem[:13]
        if "population" in data:  # selfplay champion report
            elo = {row["name"]: row["elo"] for row in data.get("league", [])}
            for name, roster in data["population"].items():
                add(SavedRoster(f"{name} ({stamp})", roster, f.name, elo.get(name),
                                "champion" if data.get("roster") == roster else ""))
        elif "roster" in data:  # optimise report
            add(SavedRoster(f"Optimised #1 ({stamp})", data["roster"], f.name))
            for i, alt in enumerate(data.get("alternatives", []), 2):
                add(SavedRoster(f"Optimised #{i} ({stamp})", alt, f.name))
    return sorted(found.values(), key=lambda r: (r.elo is None, -(r.elo or 0)))
