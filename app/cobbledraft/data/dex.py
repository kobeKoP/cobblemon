"""Read-only access to the Showdown dex export (data/dex/*.json).

Regenerate with: node sim-core/scripts/export-dex.cjs
"""
from __future__ import annotations

import json
import re
from functools import cached_property, lru_cache
from pathlib import Path

from ..paths import DEX_DIR


def to_id(text: str) -> str:
    return re.sub(r"[^a-z0-9]", "", text.lower())


class Dex:
    def __init__(self, root: Path = DEX_DIR):
        self.root = root

    def _load(self, name: str) -> dict:
        path = self.root / f"{name}.json"
        if not path.exists():
            raise FileNotFoundError(f"{path} missing - run `node sim-core/scripts/export-dex.cjs` first")
        return json.loads(path.read_text(encoding="utf-8"))

    @cached_property
    def species(self) -> dict[str, dict]:
        return self._load("species")

    @cached_property
    def learnsets(self) -> dict[str, list[str]]:
        return self._load("learnsets")

    @cached_property
    def moves(self) -> dict[str, dict]:
        return self._load("moves")

    @cached_property
    def items(self) -> dict[str, dict]:
        return self._load("items")

    @cached_property
    def abilities(self) -> dict[str, dict]:
        return self._load("abilities")

    @cached_property
    def typechart(self) -> dict[str, dict[str, int]]:
        return self._load("typechart")

    @cached_property
    def by_num(self) -> dict[int, list[str]]:
        out: dict[int, list[str]] = {}
        for sid, s in self.species.items():
            out.setdefault(s["num"], []).append(sid)
        return out

    def get(self, name_or_id: str) -> dict | None:
        return self.species.get(to_id(name_or_id))

    def out_of_battle_form(self, sid: str) -> str:
        """Mega/battle-only formes -> the form that sits in the party (Floette-Mega -> Floette-Eternal)."""
        s = self.species[sid]
        src = s.get("changesFrom") or s.get("battleOnly")
        if isinstance(src, list):
            src = src[0]
        return to_id(src) if src else sid

    def line_root(self, sid: str) -> str:
        """Root of the evolution line, used for the species clause."""
        cur = self.out_of_battle_form(sid)
        seen = set()
        while cur not in seen:
            seen.add(cur)
            s = self.species.get(cur)
            if s is None:
                break
            if s.get("prevo"):
                cur = to_id(s["prevo"])
                continue
            base = to_id(s["baseSpecies"])
            if base != cur and base in self.species:
                cur = base
                continue
            break
        return cur

    def learnset(self, sid: str) -> set[str]:
        moves = set(self.learnsets.get(sid, []))
        if not moves:
            moves = set(self.learnsets.get(self.out_of_battle_form(sid), []))
        if not moves:
            moves = set(self.learnsets.get(to_id(self.species[sid]["baseSpecies"]), []))
        return moves

    def effectiveness(self, atk_type: str, def_types: list[str]) -> float:
        mult = 1.0
        for t in def_types:
            code = self.typechart[t].get(atk_type, 0)
            mult *= {0: 1.0, 1: 2.0, 2: 0.5, 3: 0.0}[code]
        return mult


@lru_cache(maxsize=1)
def get_dex() -> Dex:
    return Dex()
