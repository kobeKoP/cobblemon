"""Roster optimiser (successive halving).

  1. Generate many legal candidate rosters (draft-bot sampling + mutations of the best).
  2. Cheap static screen: damage/speed matrix vs each opponent's roster (both sides pick their
     best 6) + meta quality of the brought 6.
  3. Simulation rounds with growing game counts and a stronger agent for the survivors.
  4. Final numbers with 95% CIs and Bo5 probabilities per opponent.
Opponents for a candidate roster R come from simulated drafts in which R is already taken, so
opponents never own R's Pokémon (exclusive draft).
"""
from __future__ import annotations

import random
from dataclasses import dataclass, field

import numpy as np

from ..data.legality import check_roster
from ..data.pool import PoolEntry
from ..data.rules import Rules
from .bring import choose_bring
from .draftsim import DraftBot, quality_model, simulate_draft
from .evaluate import Evaluator, GauntletResult

AGENTS = {
    "random": "random",
    "greedy": "greedy",
    # v2 (Dec 2026): tactical candidates + common random numbers (+ rollouts for "pro"); see `cobbledraft audit-ai`
    "lite": {"name": "search", "k": 4, "kOpp": 4, "tactical": True, "maxExtra": 4, "maxExtraOpp": 3},
    "search": {"name": "search", "k": 6, "kOpp": 5, "tactical": True, "maxExtra": 6, "maxExtraOpp": 4},
    "pro": {"name": "search", "k": 6, "kOpp": 5, "tactical": True, "depth": 1, "maxExtra": 6, "maxExtraOpp": 4, "endgame": True},
    # the v1 agents, kept for the audit ladder
    "lite_v1": {"name": "search", "k": 4, "kOpp": 4},
    "search_v1": {"name": "search", "k": 6, "kOpp": 6},
}


@dataclass
class Candidate:
    roster: list[PoolEntry]
    static: float = 0.0
    result: GauntletResult | None = None
    opponents: list[tuple[str, list[PoolEntry]]] = field(default_factory=list)

    @property
    def key(self) -> tuple[str, ...]:
        return tuple(sorted(e.species_id for e in self.roster))

    @property
    def points(self) -> int:
        return sum(e.points for e in self.roster)


class RosterOptimiser:
    def __init__(self, rules: Rules, pool: list[PoolEntry], evaluator: Evaluator, seed: int = 0,
                 n_opponents: int = 5, log=print, exclude: set[str] | None = None, must_have: list[PoolEntry] | None = None):
        self.rules, self.pool, self.ev = rules, pool, evaluator
        self.rng = random.Random(seed)
        self.quality = quality_model(pool, evaluator.lib)
        self.n_opp = n_opponents
        self.log = log
        self.exclude = exclude or set()
        self.must = must_have or []

    # ---------- candidates ----------
    def sample_roster(self) -> list[PoolEntry] | None:
        bot = DraftBot(lam=self.rng.uniform(0.004, 0.02), noise=self.rng.uniform(0.03, 0.15),
                       max_megas=self.rng.choice([1, 2, 2, 3]))
        roster = list(self.must)
        avail = [e for e in self.pool if e.species_id not in self.exclude and e not in roster]
        target = self.rng.randint(self.rules.draft.roster_min, self.rules.draft.roster_max)
        while len(roster) < target:
            e = bot.pick(self.rng, avail, roster, self.rules, self.quality, target)
            if e is None:
                break
            roster.append(e)
            avail.remove(e)
        return roster if not check_roster(roster, self.rules) else None

    def mutate(self, roster: list[PoolEntry]) -> list[PoolEntry] | None:
        r = list(roster)
        for _ in range(self.rng.choice([1, 1, 2, 3])):
            removable = [e for e in r if e not in self.must]
            if not removable:
                break
            out = self.rng.choice(removable)
            r.remove(out)
            left = self.rules.draft.budget - sum(e.points for e in r)
            lines = {e.line for e in r}
            options = [e for e in self.pool if e.species_id not in self.exclude and e.line not in lines
                       and e.points <= left and e not in r]
            if not options:
                return None
            weights = np.array([self.quality[e.species_id] ** 2 + 1e-3 for e in options])
            r.append(options[self.rng.choices(range(len(options)), weights=weights)[0]])
        # spend leftover budget / fill to min size
        while len(r) < self.rules.draft.roster_min:
            left = self.rules.draft.budget - sum(e.points for e in r)
            lines = {e.line for e in r}
            options = [e for e in self.pool if e.line not in lines and e.points <= left and e.species_id not in self.exclude]
            if not options:
                return None
            r.append(max(options, key=lambda e: self.quality[e.species_id]))
        return r if not check_roster(r, self.rules) else None

    def opponents_for(self, roster: list[PoolEntry], seed: int) -> list[tuple[str, list[PoolEntry]]]:
        rosters = simulate_draft(self.pool, self.rules, self.quality, seed=seed, taken={0: roster})
        return [(f"opp{i}", r) for i, r in enumerate(rosters[1:1 + self.n_opp], 1)]

    # ---------- scoring ----------
    def static_score(self, c: Candidate) -> float:
        scores = []
        for _, opp in c.opponents:
            mu = self.ev.sim.matchups(self.ev.paste(c.roster), self.ev.paste(opp))
            mine, s_me = choose_bring(c.roster, mu, self.rules)
            mu_t = {"off": np.array(mu["def"]).T.tolist(), "def": np.array(mu["off"]).T.tolist(),
                    "speedA": mu["speedB"], "speedB": mu["speedA"]}
            theirs, s_opp = choose_bring(opp, mu_t, self.rules)
            q_me = np.mean([self.quality[e.species_id] for e in mine])
            q_opp = np.mean([self.quality[e.species_id] for e in theirs])
            scores.append((s_me - s_opp) + 1.5 * (q_me - q_opp))
        return float(np.mean(scores) + 0.3 * np.min(scores))

    # ---------- main loop ----------
    def run(self, n_candidates: int = 120, rounds: list[tuple[int, int, str]] | None = None,
            shared_opponents: bool = False, drafts: int = 1,
            strong: list[tuple[str, list[PoolEntry]]] | None = None,
            seeds: list[list[PoolEntry]] | None = None) -> list[Candidate]:
        """strong: reference rosters every candidate must also face (strength test, species may overlap).
        seeds: rosters to include as candidates (e.g. previous champions / meta rosters)."""
        strong = strong or []
        # rounds: (keep_top, games_per_opponent, agent) applied in sequence
        rounds = rounds or [(16, 16, "lite"), (6, 40, "lite"), (3, 60, "search")]
        cands: dict[tuple, Candidate] = {}
        for r in seeds or []:
            if not check_roster(r, self.rules):
                cands.setdefault(Candidate(r).key, Candidate(list(r)))
        tries = 0
        while len(cands) < n_candidates and tries < n_candidates * 5:
            tries += 1
            r = self.sample_roster()
            if r:
                cands.setdefault(Candidate(r).key, Candidate(r))
        self.log(f"generated {len(cands)} candidate rosters")
        base_opps = self.opponents_for(next(iter(cands.values())).roster, seed=777) if shared_opponents else None

        def prep(c: Candidate):
            if not c.opponents:
                if shared_opponents:
                    # same opponent field for every candidate (fair comparison); drop clashes with our picks
                    mine = {e.line for e in c.roster}
                    c.opponents = [(n, [e for e in o if e.line not in mine]) for n, o in base_opps]
                else:
                    # bots draft around this roster; same seeds for every candidate -> comparable fields
                    c.opponents = [o for d in range(drafts) for o in self.opponents_for(c.roster, seed=777 + d)]
                c.opponents = c.opponents + [(n, r) for n, r in strong if Candidate(r).key != c.key]
            c.static = self.static_score(c)

        for c in cands.values():
            prep(c)
        # local search on the static score
        pool_sorted = sorted(cands.values(), key=lambda c: -c.static)
        if not pool_sorted:  # no legal roster with these must-haves (e.g. budget)
            return []
        for gen in range(3):
            parents = pool_sorted[:10]
            for p in parents:
                for _ in range(4):
                    m = self.mutate(p.roster)
                    if m:
                        c = Candidate(m)
                        if c.key not in cands:
                            prep(c)
                            cands[c.key] = c
            pool_sorted = sorted(cands.values(), key=lambda c: -c.static)
            self.log(f"static search gen {gen + 1}: best {pool_sorted[0].static:.3f} ({len(cands)} rosters)")

        survivors = pool_sorted[:rounds[0][0] * 2]
        for rnd, (keep, games, agent) in enumerate(rounds):
            for c in survivors:
                c.result = self.ev.gauntlet(c.roster, c.opponents, games=games, agent=AGENTS[agent], seed=rnd + 1)
            survivors = sorted(survivors, key=lambda c: -c.result.fitness())[:keep]
            best = survivors[0]
            lo, hi = best.result.game_ci()
            self.log(f"sim round {rnd + 1} ({agent}, {games} games/opp, {len(survivors)} kept): best mean Bo5 "
                     f"{best.result.mean_bo:.1%}, worst {best.result.worst_bo:.1%}, game win {best.result.mean_game:.1%} "
                     f"[{lo:.1%}-{hi:.1%}]")
        return survivors
