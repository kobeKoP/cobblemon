"""Is the battle AI good enough to judge teams?  (`cobbledraft audit-ai`)

A team is only as good as the simulation that picked it, so the AI is audited three ways:

1. Tactical test suite (sim-core/test/puzzles.cjs): positions where strong VGC players agree on
   what (not) to do - Fake Out the Trick Room setter, no Fake Out into Armor Tail, no Electric
   move into Lightning Rod, no Earthquake into your own weakened partner, Trick Room when slower,
   finish with priority... Pass rate per AI level.
2. Strength ladder: every AI level plays every other in *mirror matches* (both sides use the same
   team, sides swapped), so the only difference is decision quality. Bradley-Terry -> Elo with CIs.
   The curve shows how much a stronger AI still gains: if it flattens, more search no longer
   changes outcomes much.
3. Ranking stability: the same rosters are ranked by a round robin under two AI levels. If the
   ranking barely moves when the AI gets much stronger (Spearman rank correlation near 1, same
   #1), team conclusions do not hinge on AI weaknesses.
"""
from __future__ import annotations

import json
import math
import os
import subprocess
import time
from dataclasses import dataclass, field

import numpy as np

from ..paths import SIM_CORE_DIR
from .stats import bradley_terry, wilson

LADDER_LABELS = {
    "random": "Random moves",
    "greedy": "Greedy (1-turn damage heuristic)",
    "lite_v1": "Search v1 lite (narrow candidates, before this audit)",
    "search_v1": "Search v1 (narrow candidates, before this audit)",
    "lite": "Search v2 lite (tactical candidates, common random numbers)",
    "search": "Search v2 (wider)",
    "pro": "Search v2 pro (wider + 1-turn rollouts)",
}


def run_puzzles(agents: dict[str, object], reps: int = 8) -> dict[str, list[dict]]:
    out = {}
    for name, spec in agents.items():
        env = {**os.environ, "PUZZLE_JSON": "1"}
        arg = spec if isinstance(spec, str) else json.dumps(spec)
        p = subprocess.run(["node", str(SIM_CORE_DIR / "test" / "puzzles.cjs"), str(reps), arg],
                           capture_output=True, text=True, env=env, cwd=SIM_CORE_DIR, timeout=3600)
        if p.returncode != 0:
            raise RuntimeError(p.stderr[-2000:])
        out[name] = json.loads(p.stdout)[0]["results"]
    return out


@dataclass
class Ladder:
    names: list[str]
    wins: np.ndarray
    games: np.ndarray
    seconds: dict[str, float] = field(default_factory=dict)

    @property
    def elo(self) -> np.ndarray:
        return bradley_terry(self.wins) * 400 / math.log(10) + 1500

    def head_to_head(self, a: str, b: str) -> tuple[float, tuple[float, float], int]:
        i, j = self.names.index(a), self.names.index(b)
        g = int(self.games[i, j])
        return (self.wins[i, j] / g if g else 0.5), wilson(self.wins[i, j], g), g


def ladder(ev, teams: list[str], agents: dict[str, object], games: int = 20, log=print) -> Ladder:
    """Mirror matches: for each team T and each agent pair (a, b): T (agent a) vs T (agent b)."""
    names = list(agents)
    k = len(names)
    wins, gm = np.zeros((k, k)), np.zeros((k, k))
    jobs, idx = [], []
    for i in range(k):
        for j in range(i + 1, k):
            for t, team in enumerate(teams):
                jobs.append({"fmt": ev.rules.engine.format_id, "team_a": team, "team_b": team, "games": games,
                             "agent_a": agents[names[i]], "agent_b": agents[names[j]], "seed_base": 5000 + 31 * t + i * 7 + j})
                idx.append((i, j))
    t0 = time.time()
    res = ev.sim.run_many(jobs, progress=lambda d, n: log(f"  ladder {d}/{n} jobs ({time.time() - t0:.0f}s)")
                          if d and (d % max(1, n // 10) == 0 or d == n) else None)
    for (i, j), r in zip(idx, res):
        w = r.score_a * r.games
        wins[i, j] += w
        wins[j, i] += r.games - w
        gm[i, j] += r.games
        gm[j, i] += r.games
    return Ladder(names, wins, gm)


def speed(ev, team_a: str, team_b: str, agents: dict[str, object], games: int = 19) -> dict[str, float]:
    """Games per second on the whole worker pool (uncached)."""
    out = {}
    for name, spec in agents.items():
        t0 = time.time()
        r = ev.sim.run(ev.rules.engine.format_id, team_a, team_b, games=games, agent_a=spec, agent_b=spec,
                       seed_base=int(time.time()) % 100000)
        out[name] = r.games / max(1e-6, time.time() - t0)
    return out


def spearman(a: np.ndarray, b: np.ndarray) -> float:
    ra, rb = np.argsort(np.argsort(-a)), np.argsort(np.argsort(-b))
    n = len(a)
    return float(1 - 6 * ((ra - rb) ** 2).sum() / (n * (n * n - 1))) if n > 1 else 1.0


def audit_markdown(puzzles: dict | None, lad: Ladder | None, speeds: dict | None, stab: dict | None) -> str:
    L = ["# Battle AI audit", "",
         "_A team is only as good as the simulation that picked it. These checks measure the AI that plays the "
         "simulated battles._", ""]
    if puzzles:
        names = list(puzzles)
        L += ["## 1. Tactical test suite", "",
              "Positions where strong doubles players agree on the right play. Search agents play a mixed "
              "(Nash) strategy, so a pass rate below 100% can be a deliberate mix rather than a blunder.", "",
              "| Position | What a strong player does | " + " | ".join(names) + " |",
              "|---|---|" + "---:|" * len(names)]
        for row_i, row in enumerate(puzzles[names[0]]):
            cells = [f"{puzzles[n][row_i]['pass']}/{puzzles[n][row_i]['reps']}" for n in names]
            L.append(f"| {row['id']} | {row['why']} | " + " | ".join(cells) + " |")
        tot = []
        for n in names:
            p = sum(r["pass"] for r in puzzles[n])
            t = sum(r["reps"] for r in puzzles[n])
            tot.append(f"**{100 * p / t:.0f}%**")
        L += ["| **Total** | | " + " | ".join(tot) + " |", ""]
    if lad:
        elo = lad.elo
        order = np.argsort(-elo)
        L += ["## 2. Strength ladder (mirror matches)", "",
              "Each AI level plays each other level with the *same* team on both sides (sides swapped every "
              "game), over several teams. Only decision quality differs.", "",
              "| AI level | Elo | Games |" + (" Speed (games/s) |" if speeds else ""),
              "|---|---:|---:|" + ("---:|" if speeds else "")]
        for i in order:
            n = lad.names[i]
            L.append(f"| {LADDER_LABELS.get(n, n)} | {elo[i]:.0f} | {int(lad.games[i].sum())} |"
                     + (f" {speeds.get(n, 0):.2f} |" if speeds else ""))
        L += ["", "Head-to-head (row's game win % vs column, 95% CI):", "",
              "| | " + " | ".join(lad.names) + " |", "|---|" + "---:|" * len(lad.names)]
        for i, a in enumerate(lad.names):
            cells = []
            for j, b in enumerate(lad.names):
                if i == j:
                    cells.append("-")
                else:
                    p, (lo, hi), g = lad.head_to_head(a, b)
                    cells.append(f"{100 * p:.0f}% ({100 * lo:.0f}-{100 * hi:.0f})")
            L.append(f"| {a} | " + " | ".join(cells) + " |")
        L.append("")
    if stab:
        L += ["## 3. Do team rankings depend on the AI?", "",
              f"The same {len(stab['names'])} rosters ranked by a round robin under two AI levels "
              f"({stab['games']} games per pairing each).", "",
              f"- Spearman rank correlation: **{stab['spearman']:.2f}** (1 = identical order)",
              f"- Same #1: **{'yes' if stab['same_top'] else 'no'}**; "
              f"top-3 overlap: **{stab['top3_overlap']}/3**", "",
              "| Roster | " + " | ".join(f"Elo ({a})" for a in stab["agents"]) + " | Rank change |",
              "|---|" + "---:|" * (len(stab["agents"]) + 1)]
        e1, e2 = np.array(stab["elo"][0]), np.array(stab["elo"][1])
        r1, r2 = np.argsort(np.argsort(-e1)), np.argsort(np.argsort(-e2))
        for i in np.argsort(-e2):
            L.append(f"| {stab['names'][i]} | {e1[i]:.0f} | {e2[i]:.0f} | {int(r1[i]) - int(r2[i]):+d} |")
        L.append("")
    L += ["## What this does not prove", "",
          "- No public AI plays doubles at top-human level yet (the best published agents reach roughly upper-ladder "
          "strength). These checks show the AI avoids known blunders, that more search stops changing results, and "
          "that team rankings are robust to the AI level - not that it equals a world-class player.",
          "- The AI sees the opponent's sets (both sides equally). Real players infer sets from usage data, so "
          "surprise sets are under-valued.",
          "- One-turn lookahead with a 1-turn rollout: long plans (e.g. stalling out Trick Room turns) are only "
          "partly understood."]
    return "\n".join(L)
