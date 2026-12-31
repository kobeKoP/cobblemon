"""Strategy library loader + archetype detection, and simple pattern mining from sim results."""
from __future__ import annotations

from collections import defaultdict
from pathlib import Path

import yaml

from ..analysis.stats import wilson
from ..data.dex import to_id
from ..data.legality import PokemonSet

LIB_PATH = Path(__file__).with_name("library.yaml")


def load_library(path: Path = LIB_PATH) -> list[dict]:
    return yaml.safe_load(path.read_text(encoding="utf-8"))


def detect(sets: list[PokemonSet], library: list[dict] | None = None) -> list[dict]:
    """Archetypes present on a team, with which members enable them."""
    library = library or load_library()
    found = []
    for arch in library:
        d = arch["detect"]
        moves, abilities = set(d.get("moves", [])), set(d.get("abilities", []))
        items, species = set(d.get("items", [])), set(d.get("species", []))
        hits, members = 0, []
        for s in sets:
            h = len({to_id(m) for m in s.moves} & moves) + (to_id(s.ability) in abilities) + \
                (to_id(s.item) in items) + (s.species in species)
            if h:
                hits += h
                members.append(s.species)
        if hits >= d.get("min_hits", 1):
            found.append({**arch, "members": members, "hits": hits})
    return found


def lead_stats(results: list[dict], side: str = "a", min_games: int = 4) -> list[dict]:
    """Win rate per lead pair from simulation summaries (pattern mining)."""
    agg: dict[tuple, list[float]] = defaultdict(list)
    for r in results:
        leads = tuple(sorted(r["brought"][side]["leads"]))
        agg[leads].append(1.0 if r["winner"] == side else 0.5 if r["winner"] == "tie" else 0.0)
    out = []
    for leads, vals in agg.items():
        if len(vals) >= min_games:
            lo, hi = wilson(sum(vals), len(vals))
            out.append({"leads": leads, "games": len(vals), "win": sum(vals) / len(vals), "ci": (lo, hi)})
    return sorted(out, key=lambda x: -x["win"])


def pick_stats(results: list[dict], side: str = "a", min_games: int = 4) -> list[dict]:
    """Win rate when each Pokémon was among the 4 picked (vs. when it was not)."""
    names = {n for r in results for n in r["brought"][side]["picked"]}
    out = []
    for n in names:
        w_in = [1.0 if r["winner"] == side else 0.0 for r in results if n in r["brought"][side]["picked"]]
        w_out = [1.0 if r["winner"] == side else 0.0 for r in results if n not in r["brought"][side]["picked"]]
        if len(w_in) >= min_games:
            out.append({"name": n, "games": len(w_in), "win_when_picked": sum(w_in) / len(w_in),
                        "win_when_not": (sum(w_out) / len(w_out)) if w_out else None})
    return sorted(out, key=lambda x: -x["win_when_picked"])
