"""Proof checks for the catalogue's best team and for the AI (`cobbledraft verify-best`, `cobbledraft ai-strength`).

verify-best: is the #1 roster really (locally) optimal?
  Every one-Pokemon swap that keeps the roster legal (best replacements by quality + best one sharing a type)
  is played against the same opponents (the other finalists + bot-drafted rosters around it) with the SAME
  dice (common random numbers), first with the fast AI (screen), then the best variants with the pro AI.
  If a variant beats the original by more than ~2 standard errors, the #1 team is not optimal: it is reported.

ai-strength: is the pro AI close to what deeper search can find?
  Pro vs a much deeper "oracle" search, every pairing played both ways (teams swap AIs), so team strength cancels.
  ~50% = the pro AI loses little to 5-10x more thinking; >55% for the oracle = room for improvement.
"""
from __future__ import annotations

import math

import numpy as np

from ..analysis.stats import wilson
from ..data.legality import check_roster
from ..data.pool import PoolEntry

ORACLE = {"name": "search", "k": 10, "kOpp": 8, "tactical": True, "maxExtra": 10, "maxExtraOpp": 6,
          "samples": 4, "depth": 2, "endgame": True}


def neighbours(roster: list[PoolEntry], entries: list[PoolEntry], rules, quality: dict[str, float],
               per_slot: int = 3, types_of=lambda e: set()) -> list[tuple[str, list[PoolEntry]]]:
    """All 1-swap variants: per removed member the best `per_slot` legal replacements + the best that shares a type."""
    out, seen = [], set()
    for gone in roster:
        rest = [e for e in roster if e is not gone]
        left = rules.draft.budget - sum(e.points for e in rest)
        lines = {e.line for e in rest}
        opts = sorted((e for e in entries if e.line not in lines and e.points <= left and e not in roster),
                      key=lambda e: -quality.get(e.species_id, 0))
        picked = []
        for e in opts:
            if len(picked) >= per_slot:
                break
            if not check_roster(rest + [e], rules):
                picked.append(e)
        gtypes = types_of(gone)
        if gtypes:
            same = next((e for e in opts if types_of(e) & gtypes and e not in picked
                         and not check_roster(rest + [e], rules)), None)
            if same:
                picked.append(same)
        for e in picked:
            key = frozenset(x.species_id for x in rest + [e])
            if key not in seen:
                seen.add(key)
                out.append((f"-{gone.name} +{e.name}", rest + [e]))
    # room left for one more member? (rosters are 10-12)
    if len(roster) < rules.draft.roster_max:
        left = rules.draft.budget - sum(e.points for e in roster)
        lines = {e.line for e in roster}
        adds = sorted((e for e in entries if e.line not in lines and e.points <= left and e not in roster),
                      key=lambda e: -quality.get(e.species_id, 0))
        for e in [e for e in adds if not check_roster(roster + [e], rules)][:per_slot]:
            out.append((f"+{e.name}", roster + [e]))
    return out


def score_rosters(ev, export, variants, opponents, games: int, agent, seed: int = 4100, progress=None):
    """Mean game win% of each roster vs every opponent; same seeds per opponent for every roster (CRN)."""
    jobs, idx = [], []
    for vi, (_, r) in enumerate(variants):
        for oi, (_, o) in enumerate(opponents):
            mine, theirs = ev.bring(r, o)
            jobs.append({"fmt": ev.rules.engine.format_id, "games": games, "agent_a": agent, "agent_b": agent,
                         "team_a": export(mine), "team_b": export(theirs), "seed_base": seed + oi})
            idx.append((vi, oi))
    res = ev.sim.run_many(jobs, progress=progress)
    P = np.zeros((len(variants), len(opponents)))
    for (vi, oi), r in zip(idx, res):
        P[vi, oi] = r.score_a
    return P


def paired_diff(P: np.ndarray, base: int, games: int) -> list[tuple[float, float]]:
    """(mean difference vs the base row, standard error) per row; SE from per-opponent differences (paired)."""
    out = []
    for i in range(P.shape[0]):
        d = P[i] - P[base]
        n = len(d)
        sd = float(np.std(d, ddof=1)) if n > 1 else 0.0
        # floor: binomial noise of a difference of two win rates with CRN correlation ~0.5
        floor = math.sqrt(2 * 0.25 / (games * n)) * math.sqrt(0.5)
        out.append((float(d.mean()), max(sd / math.sqrt(n), floor)))
    return out


def ai_strength(sim, fmt: str, pairs: list[tuple[str, str, str, str]], games: int, pro: dict, oracle: dict = ORACLE,
                progress=None):
    """pairs: (nameA, pasteA, nameB, pasteB); each played both ways. Returns oracle game win%, CI, games, rows."""
    jobs = []
    for i, (_, pa, _, pb) in enumerate(pairs):
        jobs.append({"fmt": fmt, "games": games, "agent_a": oracle, "agent_b": pro, "team_a": pa, "team_b": pb, "seed_base": 600 + i})
        jobs.append({"fmt": fmt, "games": games, "agent_a": pro, "agent_b": oracle, "team_a": pa, "team_b": pb, "seed_base": 600 + i})
    res = sim.run_many(jobs, progress=progress)
    w = g = 0.0
    rows = []
    for k, r in enumerate(res):
        na, _, nb, _ = pairs[k // 2]
        oracle_score = r.score_a if k % 2 == 0 else 1 - r.score_a
        w += oracle_score * r.games
        g += r.games
        rows.append((na, nb, "oracle plays A" if k % 2 == 0 else "oracle plays B", oracle_score, r.games))
    return w / g if g else 0.0, wilson(w, g), int(g), rows
