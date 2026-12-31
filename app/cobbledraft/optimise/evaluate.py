"""Roster-vs-roster evaluation by simulation, with uncertainty."""
from __future__ import annotations

from dataclasses import dataclass, field

import numpy as np

from ..analysis.stats import best_of, wilson
from ..data.pool import PoolEntry
from ..data.rules import Rules
from ..data.sets import SetLibrary, export_team
from ..sim.client import BatchResult, SimClient
from .bring import choose_bring


@dataclass
class MatchResult:
    opponent: str
    bring_me: list[str]
    bring_opp: list[str]
    games: int
    p_game: float
    ci: tuple[float, float]
    p_bo: float
    team_me: str = ""
    team_opp: str = ""
    sim: BatchResult | None = None


@dataclass
class GauntletResult:
    matches: list[MatchResult] = field(default_factory=list)

    @property
    def mean_bo(self) -> float:
        return float(np.mean([m.p_bo for m in self.matches])) if self.matches else 0.0

    @property
    def worst_bo(self) -> float:
        return float(min(m.p_bo for m in self.matches)) if self.matches else 0.0

    @property
    def mean_game(self) -> float:
        return float(np.mean([m.p_game for m in self.matches])) if self.matches else 0.0

    @property
    def games(self) -> int:
        return sum(m.games for m in self.matches)

    def game_ci(self) -> tuple[float, float]:
        wins = sum(m.p_game * m.games for m in self.matches)
        return wilson(wins, self.games)

    def fitness(self, worst_weight: float = 0.3) -> float:
        return (1 - worst_weight) * self.mean_bo + worst_weight * self.worst_bo


class Evaluator:
    def __init__(self, rules: Rules, lib: SetLibrary, sim: SimClient, agent: str | dict = "greedy", games: int = 40):
        self.rules, self.lib, self.sim, self.agent, self.games = rules, lib, sim, agent, games

    def paste(self, roster: list[PoolEntry], overrides: dict | None = None) -> str:
        overrides = overrides or {}
        return export_team([overrides.get(e.species_id) or self.lib.info(e.species_id).base for e in roster], self.lib.dex)

    def bring(self, my: list[PoolEntry], opp: list[PoolEntry]) -> tuple[list[PoolEntry], list[PoolEntry]]:
        mu = self.sim.matchups(self.paste(my), self.paste(opp))
        mine, _ = choose_bring(my, mu, self.rules)
        mu_t = {"off": np.array(mu["def"]).T.tolist(), "def": np.array(mu["off"]).T.tolist(),
                "speedA": mu["speedB"], "speedB": mu["speedA"]}
        theirs, _ = choose_bring(opp, mu_t, self.rules)
        return mine, theirs

    def match(self, my: list[PoolEntry], opp: list[PoolEntry], name: str = "opp", games: int | None = None,
              agent_me=None, agent_opp=None, seed: int = 0, keep_logs: int = 0,
              bring_me: list[PoolEntry] | None = None, bring_opp: list[PoolEntry] | None = None,
              opp_sets: dict | None = None, my_sets: dict | None = None) -> MatchResult:
        games = games or self.games
        if bring_me is None or bring_opp is None:
            m6, o6 = self.bring(my, opp)
            bring_me, bring_opp = bring_me or m6, bring_opp or o6
        team_a = export_team(self.lib.team([e.species_id for e in bring_me], overrides=my_sets), self.lib.dex)
        team_b = export_team(self.lib.team([e.species_id for e in bring_opp], overrides=opp_sets), self.lib.dex)
        r = self.sim.run(self.rules.engine.format_id, team_a, team_b, games=games,
                         agent_a=agent_me or self.agent, agent_b=agent_opp or self.agent, seed_base=seed,
                         keep_logs=keep_logs)
        p = r.score_a
        ci = wilson(r.wins_a + 0.5 * r.ties, r.games)
        return MatchResult(opponent=name, bring_me=[e.name for e in bring_me], bring_opp=[e.name for e in bring_opp],
                           games=r.games, p_game=p, ci=ci, p_bo=best_of(p, self.rules.battle.best_of),
                           team_me=team_a, team_opp=team_b, sim=r)

    def gauntlet(self, my: list[PoolEntry], opponents: list[tuple[str, list[PoolEntry]]], games: int | None = None,
                 seed: int = 0, agent=None) -> GauntletResult:
        return GauntletResult([self.match(my, opp, name, games, seed=seed, agent_me=agent, agent_opp=agent)
                               for name, opp in opponents])
