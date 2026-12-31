"""Simulated snake drafts. Used to (a) build a realistic gauntlet of opponent rosters
and (b) model opponents in the live draft assistant.

Bot drafters maximise quality under the budget: value = quality - lam * points, with a hard
feasibility check so they can always complete a legal roster.
"""
from __future__ import annotations

import math
import random
from dataclasses import dataclass

from ..data.dex import Dex, get_dex
from ..data.pool import PoolEntry
from ..data.rules import Rules
from ..data.sets import SetLibrary


def quality_model(pool: list[PoolEntry], lib: SetLibrary, dex: Dex | None = None) -> dict[str, float]:
    """0..1 quality per species: mostly ladder usage at high rating, partly base stats."""
    dex = dex or get_dex()
    usage = {e.species_id: lib.viability(e.species_id) for e in pool}
    umax = max(usage.values()) or 1.0
    bst = {e.species_id: sum(dex.species[e.species_id]["baseStats"].values()) for e in pool}
    bmin, bmax = min(bst.values()), max(bst.values())
    q = {}
    for e in pool:
        u = math.sqrt(usage[e.species_id] / umax)  # sqrt: compress the top
        b = (bst[e.species_id] - bmin) / max(1, bmax - bmin)
        q[e.species_id] = 0.75 * u + 0.25 * b
    return q


@dataclass
class DraftBot:
    lam: float = 0.012          # price of a point in quality units
    noise: float = 0.05
    max_megas: int = 2

    def pick(self, rng: random.Random, available: list[PoolEntry], roster: list[PoolEntry], rules: Rules,
             quality: dict[str, float], target_size: int) -> PoolEntry | None:
        spent = sum(e.points for e in roster)
        left = rules.draft.budget - spent
        slots_after = max(0, rules.draft.roster_min - len(roster) - 1)
        lines = {e.line for e in roster}
        megas = sum(e.is_mega for e in roster)
        cheap = sorted(e.points for e in available)
        best, best_v = None, -1e9
        for e in available:
            if e.line in lines or e.points > left:
                continue
            if left - e.points < sum(cheap[:slots_after]):
                continue
            if e.is_mega and megas >= self.max_megas:
                continue
            v = quality[e.species_id] - self.lam * e.points + rng.gauss(0, self.noise)
            if v > best_v:
                best, best_v = e, v
        return best


def snake_order(players: int, rounds: int, kind: str = "snake") -> list[int]:
    order = []
    for r in range(rounds):
        seq = list(range(players))
        if kind == "snake" and r % 2 == 1:
            seq.reverse()
        order += seq
    return order


def simulate_draft(pool: list[PoolEntry], rules: Rules, quality: dict[str, float], seed: int = 0,
                   taken: dict[int, list[PoolEntry]] | None = None, bots: list[DraftBot] | None = None,
                   my_seat: int | None = None) -> list[list[PoolEntry]]:
    """Runs a full draft (optionally continuing from `taken` picks). Returns rosters per seat."""
    rng = random.Random(seed)
    n = rules.draft.players
    bots = bots or [DraftBot(lam=rng.uniform(0.008, 0.016), noise=rng.uniform(0.03, 0.08)) for _ in range(n)]
    rosters = {i: list((taken or {}).get(i, [])) for i in range(n)}
    gone = {e.species_id for r in rosters.values() for e in r} if rules.draft.exclusive_picks else set()
    targets = {i: rng.randint(rules.draft.roster_min, rules.draft.roster_max) for i in range(n)}
    for seat in snake_order(n, rules.draft.roster_max, rules.draft.type):
        if len(rosters[seat]) >= targets[seat]:
            continue
        avail = [e for e in pool if e.species_id not in gone]
        e = bots[seat].pick(rng, avail, rosters[seat], rules, quality, targets[seat])
        if e is None:
            continue
        rosters[seat].append(e)
        if rules.draft.exclusive_picks:
            gone.add(e.species_id)
    return [rosters[i] for i in range(n)]
