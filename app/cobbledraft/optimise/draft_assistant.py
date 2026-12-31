"""Live draft assistant for an exclusive snake draft.

For each candidate next pick, the rest of the draft is simulated several times (opponents are
draft bots; our own later picks use the same bot policy), and our expected final roster is scored
against the other seats' final rosters. Monte Carlo over draft continuations = expected value of
the pick, with its spread.
"""
from __future__ import annotations

import random
from dataclasses import dataclass, field

import numpy as np
import yaml

from ..data.dex import to_id
from ..data.pool import PoolEntry
from ..data.rules import Rules
from .draftsim import DraftBot, simulate_draft, snake_order
from .roster import Candidate, RosterOptimiser


@dataclass
class DraftState:
    my_seat: int                      # 0-based
    picks: dict[int, list[PoolEntry]]
    names: list[str] = field(default_factory=list)

    @property
    def total_picks(self) -> int:
        return sum(len(v) for v in self.picks.values())

    def taken(self) -> set[str]:
        return {e.species_id for v in self.picks.values() for e in v}


def load_state(rules: Rules, entries: list[PoolEntry], path=None) -> DraftState:
    path = path or (rules.folder / "draft_state.yaml")
    data = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
    by_name = {to_id(e.name): e for e in entries}
    picks = {}
    for seat, names in (data.get("picks") or {}).items():
        lst = []
        for n in names or []:
            e = by_name.get(to_id(n))
            if e is None:
                raise ValueError(f"draft_state: '{n}' is not in the pool")
            lst.append(e)
        picks[int(seat) - 1] = lst
    for i in range(rules.draft.players):
        picks.setdefault(i, [])
    return DraftState(my_seat=int(data.get("my_seat", 1)) - 1, picks=picks, names=data.get("players") or [])


def whose_turn(state: DraftState, rules: Rules) -> int | None:
    order = snake_order(rules.draft.players, rules.draft.roster_max, rules.draft.type)
    counts = {i: 0 for i in range(rules.draft.players)}
    done = {i: len(v) for i, v in state.picks.items()}
    for seat in order:
        if counts[seat] < done[seat]:
            counts[seat] += 1
            continue
        return seat
    return None


@dataclass
class PickEval:
    entry: PoolEntry
    mean: float
    sd: float
    rollouts: int
    example_roster: list[PoolEntry]


def recommend(opt: RosterOptimiser, state: DraftState, n_candidates: int = 15, rollouts: int = 6,
              seed: int = 0, log=print) -> list[PickEval]:
    rules, pool = opt.rules, opt.pool
    me = state.my_seat
    mine = state.picks[me]
    taken = state.taken()
    avail = [e for e in pool if e.species_id not in taken]
    lines = {e.line for e in mine}
    left = rules.draft.budget - sum(e.points for e in mine)
    slots_after = max(0, rules.draft.roster_min - len(mine) - 1)
    cheap = sorted(e.points for e in avail)
    feasible = [e for e in avail if e.line not in lines and e.points <= left
                and left - e.points >= sum(cheap[:slots_after])]
    # pre-rank by quality + complementarity (cheap filter), then roll out the best few
    ranked = sorted(feasible, key=lambda e: -opt.quality[e.species_id])[:n_candidates]
    rng = random.Random(seed)
    out = []
    for i, cand in enumerate(ranked):
        scores, example = [], None
        for r in range(rollouts):
            picks = {k: list(v) for k, v in state.picks.items()}
            picks[me] = picks[me] + [cand]
            bots = [DraftBot(lam=rng.uniform(0.008, 0.016), noise=rng.uniform(0.03, 0.08)) for _ in range(rules.draft.players)]
            bots[me] = DraftBot(lam=0.012, noise=0.02)
            final = simulate_draft(pool, rules, opt.quality, seed=seed * 1000 + r, taken=picks, bots=bots)
            c = Candidate(final[me])
            c.opponents = [(f"seat{k + 1}", ro) for k, ro in enumerate(final) if k != me and ro]
            scores.append(opt.static_score(c))
            example = example or final[me]
        out.append(PickEval(cand, float(np.mean(scores)), float(np.std(scores)), rollouts, example))
        log(f"[{i + 1}/{len(ranked)}] {cand.name} ({cand.points} pts): {np.mean(scores):.3f} ± {np.std(scores):.3f}")
    return sorted(out, key=lambda p: -p.mean)
