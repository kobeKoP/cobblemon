"""Round-robin league between rosters -> pairwise win matrix + Bradley-Terry (Elo-scale) ratings.

Used as the strongest test of a roster: it must beat other optimised rosters and 'meta' rosters
built purely from ladder usage, not just bot-drafted fields. Species may overlap between rosters
here (it's a strength test, not a real draft).
"""
from __future__ import annotations

import math
from dataclasses import dataclass

import numpy as np

from ..analysis.stats import bradley_terry, wilson
from ..data.legality import check_roster
from ..data.pool import PoolEntry
from .evaluate import Evaluator
from .roster import AGENTS


@dataclass
class LeagueResult:
    names: list[str]
    rosters: list[list[PoolEntry]]
    wins: np.ndarray        # wins[i, j] = games i won vs j (ties count half)
    games: np.ndarray
    elo: np.ndarray

    def table(self) -> list[dict]:
        rows = []
        for i, n in enumerate(self.names):
            w, g = self.wins[i].sum(), self.games[i].sum()
            lo, hi = wilson(w, int(g))
            rows.append({"name": n, "elo": float(self.elo[i]), "win": w / g if g else 0, "ci": (lo, hi), "games": int(g)})
        return sorted(rows, key=lambda r: -r["elo"])


def meta_rosters(pool: list[PoolEntry], rules, quality: dict[str, float], n: int = 3) -> list[list[PoolEntry]]:
    """Rosters a strong human might draft: highest ladder-usage Pokémon under budget (different price weights)."""
    out, seen = [], set()
    megas = sorted((e for e in pool if e.is_mega), key=lambda e: -quality[e.species_id])
    variants = [(0.004, None), (0.018, None)] + [(0.010, m) for m in megas[:n]]
    for lam, forced in variants:
        roster: list[PoolEntry] = [forced] if forced else []
        avail = sorted((e for e in pool if e not in roster), key=lambda e: -(quality[e.species_id] - lam * e.points))
        while len(roster) < rules.draft.roster_min:
            left = rules.draft.budget - sum(e.points for e in roster)
            need = rules.draft.roster_min - len(roster) - 1
            cheap = sorted(e.points for e in avail)
            lines = {e.line for e in roster}
            pick = next((e for e in avail if e.line not in lines and e.points <= left - sum(cheap[:need])
                         and sum(x.is_mega for x in roster) + e.is_mega <= 2), None)
            if pick is None:
                break
            roster.append(pick)
            avail.remove(pick)
        key = tuple(sorted(e.species_id for e in roster))
        if not check_roster(roster, rules) and key not in seen:
            seen.add(key)
            out.append(roster)
    return out[:n + 1]


def round_robin(ev: Evaluator, named: list[tuple[str, list[PoolEntry]]], games: int = 30, agent: str = "lite",
                log=print, seed: int = 0) -> LeagueResult:
    """All pairings run concurrently on the worker pool. Each side brings its best 6 for the
    pairing (damage/speed matrix) and the AI picks 4 at team preview."""
    from ..data.sets import export_team
    k = len(named)
    wins = np.zeros((k, k))
    games_m = np.zeros((k, k))
    pairs, jobs = [], []
    spec = AGENTS[agent] if isinstance(agent, str) else agent
    for i in range(k):
        for j in range(i + 1, k):
            mine, theirs = ev.bring(named[i][1], named[j][1])
            ta = export_team(ev.lib.team([e.species_id for e in mine]), ev.lib.dex)
            tb = export_team(ev.lib.team([e.species_id for e in theirs]), ev.lib.dex)
            pairs.append((i, j))
            jobs.append({"fmt": ev.rules.engine.format_id, "team_a": ta, "team_b": tb, "games": games,
                         "agent_a": spec, "agent_b": spec, "seed_base": seed + i * 97 + j})
    results = ev.sim.run_many(jobs, progress=lambda d, n: log(f"  {d}/{n} pairings done") if d and (d % max(1, n // 10) == 0 or d == n) else None)
    for (i, j), r in zip(pairs, results):
        w = r.score_a * r.games
        wins[i, j], wins[j, i] = w, r.games - w
        games_m[i, j] = games_m[j, i] = r.games
    elo = bradley_terry(wins) * 400 / math.log(10) + 1500
    return LeagueResult([n for n, _ in named], [r for _, r in named], wins, games_m, elo)


def league_markdown(res: LeagueResult) -> str:
    lines = ["| Rank | Roster | Elo (Bradley-Terry) | Game win % | 95% CI | Games |", "|---:|---|---:|---:|---|---:|"]
    for i, r in enumerate(res.table(), 1):
        lines.append(f"| {i} | {r['name']} | {r['elo']:.0f} | {100 * r['win']:.1f}% | "
                     f"{100 * r['ci'][0]:.0f}–{100 * r['ci'][1]:.0f}% | {r['games']} |")
    lines += ["", "Pairwise game win % (row vs column):", "",
              "| | " + " | ".join(res.names) + " |", "|---|" + "---:|" * len(res.names)]
    for i, n in enumerate(res.names):
        cells = [("-" if i == j else f"{100 * res.wins[i, j] / res.games[i, j]:.0f}%") for j in range(len(res.names))]
        lines.append(f"| {n} | " + " | ".join(cells) + " |")
    lines += ["", "Rosters:"]
    for n, r in zip(res.names, res.rosters):
        lines.append(f"- **{n}** ({sum(e.points for e in r)} pts): {', '.join(e.name for e in r)}")
    return "\n".join(lines)
