"""Team catalogue: a set of strong, *different* rosters, ranked by one big simulation.

Build (`cobbledraft teams`):
  1. candidates  = strong rosters from earlier runs + one optimised roster per archetype (Trick Room,
                   Tailwind, weather, Fake Out balance, ...) + a "draftable" variant of each, where
                   members you are unlikely to get from your seat are swapped for their best backup
  2. screen      = round robin of all candidates with the fast AI
  3. final       = round robin of the top N with the strongest AI (rank + Elo + CI)
  4. field test  = every finalist vs rosters drafted by bots around it (exclusive draft, like the real thing)
  5. cores       = best 4-of-roster compositions per finalist, confirmed by simulation
The result is saved as reports/<stamp>_team_catalogue.json and read by the UI.
"""
from __future__ import annotations

import json
import math
from dataclasses import asdict, dataclass, field

import numpy as np

from ..analysis.stats import best_of, wilson
from ..data.legality import check_roster
from ..data.pool import PoolEntry
from ..paths import ROOT
from ..strategies.library import detect, load_library
from . import profile as P

ARCHETYPE_SEEDS = ["trickroom", "tailwind", "rain", "sun", "sand", "snow", "fakeout_pressure", "redirection", "psyterrain"]


@dataclass
class TeamEntry:
    id: str
    name: str
    roster: list[str]
    source: str
    style: str = "Balance"
    one_liner: str = ""
    points: int = 0
    core: list[str] = field(default_factory=list)
    leads: list[str] = field(default_factory=list)
    archetypes: list[str] = field(default_factory=list)
    screen_elo: float | None = None
    elo: float | None = None
    win: float | None = None
    win_ci: tuple[float, float] | None = None
    games: int = 0
    rank: int | None = None
    finalist: bool = False
    vs: dict[str, float] = field(default_factory=dict)          # team id -> game win % (final round robin)
    field_win: float | None = None                              # vs bot-drafted opponents
    field_ci: tuple[float, float] | None = None
    field_bo5: float | None = None
    field_games: int = 0
    comps: list[dict] = field(default_factory=list)
    draft_expected: float | None = None                         # expected members you get from your seat
    draft_all: float | None = None                              # P(get the whole roster)
    seat: int | None = None


def latest_catalogue() -> dict | None:
    files = sorted((ROOT / "reports").glob("*_team_catalogue.json"), reverse=True)
    for f in files:
        try:
            return json.loads(f.read_text(encoding="utf-8")) | {"file": f.name}
        except (OSError, json.JSONDecodeError):
            continue
    return None


def archetype_rosters(opt_factory, entries: list[PoolEntry], lib, log=print, candidates: int = 60,
                      exclude: set[str] | None = None) -> list[tuple[str, list[PoolEntry]]]:
    """One optimised roster per archetype, forcing its best enabler in."""
    lib_arch = {a["id"]: a for a in load_library()}
    out = []
    for aid in ARCHETYPE_SEEDS:
        arch = lib_arch.get(aid)
        if not arch:
            continue
        enablers = [e for e in entries if e.allowed and e.species_id not in (exclude or set()) and detect([lib.info(e.species_id).base], [arch])]
        if not enablers:
            log(f"  {aid}: no enabler in the pool")
            continue
        enablers.sort(key=lambda e: -lib.viability(e.species_id))
        must = [enablers[0]]
        if aid in ("trickroom", "tailwind") and len(enablers) > 1:  # a second setter is standard
            second = next((e for e in enablers[1:] if e.line != must[0].line and e.points + must[0].points <= 30), None)
            if second:
                must.append(second)
        opt = opt_factory(must)
        best = opt.run(n_candidates=candidates, rounds=[(6, 10, "lite_v1"), (2, 24, "lite_v1")])
        if best:
            log(f"  {aid}: {', '.join(e.name for e in best[0].roster)}")
            out.append((aid, best[0].roster))
    return out


def draftable_variant(rules, entries, quality, lib, roster, seat, taken=None, threshold: float = 0.35):
    """Swap members that are probably gone before you can pick them for their best legal backup."""
    imp = {e.species_id: quality[e.species_id] for e in roster}
    plan, _ = P.draft_plan(rules, entries, quality, roster, imp, seat, sims=150, taken=taken, dex=lib.dex, lib=lib)
    new = list(roster)
    changed = False
    for step in plan:
        if step.available >= threshold:
            continue
        for b in step.backups:
            trial = [b if x is step.entry else x for x in new]
            if not check_roster(trial, rules):
                new, changed = trial, True
                break
    return new if changed else None


def summarise(dex, lib, rules, quality, roster: list[PoolEntry], comps, taken_names: set[str]) -> dict:
    core = comps[0].members if comps else roster[:rules.battle.pick]
    leads = comps[0].leads if comps else core[:2]
    core_arch = detect([lib.info(e.species_id).base for e in core])
    name = P.team_name(dex, core, roster, core_arch, quality, taken_names)
    style = P.STYLE_LABEL.get(P.team_style(core_arch), "Balance")
    return {"name": name, "style": style, "one_liner": P.one_liner(dex, lib, core, leads, core_arch),
            "core": [e.name for e in core], "leads": [e.name for e in leads],
            "archetypes": [a["name"] for a in detect([lib.info(e.species_id).base for e in roster])]}


def to_json(entries: list[TeamEntry], meta: dict) -> dict:
    return {**meta, "teams": [asdict(t) for t in entries]}


def elo_ci(wins_row: np.ndarray, games_row: np.ndarray) -> tuple[float, float]:
    w, g = float(wins_row.sum()), int(games_row.sum())
    return wilson(w, g)


def bo(p: float, n: int) -> float:
    return best_of(p, n)


__all__ = ["TeamEntry", "latest_catalogue", "archetype_rosters", "draftable_variant", "summarise", "to_json", "math"]
