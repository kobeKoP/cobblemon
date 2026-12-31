"""Bring-6 selection: which 6 of a 10-12 roster to bring against a known opposing roster.

Scored on the static damage/speed matrix (from @smogon/calc via sim-core), exhaustive over all
subsets (C(12,6)=924). The chosen 6 are then validated by simulation in evaluate.py.
"""
from __future__ import annotations

from itertools import combinations

import numpy as np

from ..data.pool import PoolEntry
from ..data.rules import Rules


def subset_score(idx: tuple[int, ...], off: np.ndarray, deff: np.ndarray, spe_a: np.ndarray, spe_b: np.ndarray) -> float:
    o = off[list(idx)]          # my subset x their mons
    d = deff[list(idx)]
    # offence: for every opposing mon, how hard can my best answer hit it (cap at OHKO)
    pressure = np.minimum(o, 1.0).max(axis=0).mean()
    # second answer matters too (doubles: you need two hitters)
    second = np.sort(np.minimum(o, 1.0), axis=0)[-2].mean() if len(idx) > 1 else 0
    # defence: how badly does their best attacker hit each of mine (lower is better)
    taken = np.minimum(d, 1.2).max(axis=1).mean()
    # speed: share of their mons I outspeed with at least one of my hard hitters
    fast = np.mean([(spe_a[list(idx)][o[:, j] > 0.5] > spe_b[j]).any() for j in range(len(spe_b))]) if len(spe_b) else 0
    return 1.0 * pressure + 0.5 * second - 0.7 * taken + 0.25 * fast


def choose_bring(my: list[PoolEntry], mu: dict, rules: Rules, k: int | None = None, top: int = 1):
    """mu: matchup dict from SimClient.matchups(my_roster_paste, their_roster_paste)."""
    k = k or rules.battle.bring
    off, deff = np.array(mu["off"]), np.array(mu["def"])
    spe_a, spe_b = np.array(mu["speedA"]), np.array(mu["speedB"])
    k = min(k, len(my))
    scored = []
    for idx in combinations(range(len(my)), k):
        megas = sum(my[i].is_mega for i in idx)
        penalty = 0.4 * max(0, megas - rules.gimmicks.max_mega_per_battle)  # a 2nd mega mostly wastes a slot
        scored.append((subset_score(idx, off, deff, spe_a, spe_b) - penalty, idx))
    scored.sort(reverse=True)
    if top == 1:
        return [my[i] for i in scored[0][1]], scored[0][0]
    return [([my[i] for i in idx], s) for s, idx in scored[:top]]
