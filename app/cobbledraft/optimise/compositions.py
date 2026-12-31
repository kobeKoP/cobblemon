"""Which 4 (or 6) of a 10-12 roster work best together?

Every subset of the roster (max 1 Mega) is scored against a field of strong opposing rosters with
the damage/speed matrix (coverage, bulk, speed), the ladder quality of its members and team
synergy (speed control, Fake Out, redirection, Intimidate, archetype completeness).
The top ones can then be confirmed by simulation (see `simulate`).
"""
from __future__ import annotations

from dataclasses import dataclass, field
from itertools import combinations

import numpy as np

from ..analysis.stats import wilson
from ..data.dex import to_id
from ..data.pool import PoolEntry
from ..strategies.library import detect
from .bring import subset_score
from .draftsim import quality_model
from .evaluate import Evaluator
from .roster import AGENTS

SPEED_CONTROL = {"tailwind", "trickroom", "icywind", "electroweb", "thunderwave", "bulldoze", "scaryface", "rocktomb"}
REDIRECT = {"followme", "ragepowder"}


@dataclass
class Composition:
    members: list[PoolEntry]
    score: float
    leads: list[PoolEntry]
    archetypes: list[str]
    roles: list[str]
    sim_win: float | None = None
    sim_ci: tuple[float, float] | None = None
    sim_games: int = 0
    per_opp: dict[str, float] = field(default_factory=dict)


def _synergy(sets) -> tuple[float, list[str]]:
    moves = {to_id(m) for s in sets for m in s.moves}
    abilities = {to_id(s.ability) for s in sets}
    roles, bonus = [], 0.0
    if moves & SPEED_CONTROL:
        roles.append("speed control")
        bonus += 0.15
    if "fakeout" in moves:
        roles.append("Fake Out")
        bonus += 0.1
    if moves & REDIRECT:
        roles.append("redirection")
        bonus += 0.08
    if "intimidate" in abilities:
        roles.append("Intimidate")
        bonus += 0.08
    if "protect" in moves or "detect" in moves:
        bonus += 0.02 * sum(1 for s in sets if {"protect", "detect"} & {to_id(m) for m in s.moves})
    if "wideguard" in moves:
        roles.append("Wide Guard")
        bonus += 0.03
    return bonus, roles


def compositions(ev: Evaluator, roster: list[PoolEntry], field_rosters: list[tuple[str, list[PoolEntry]]],
                 size: int = 4, top: int = 8) -> list[Composition]:
    lib, rules = ev.lib, ev.rules
    quality = quality_model(list(lib.pool.values()), lib)
    mats = []
    for _, opp in field_rosters:
        mu = ev.sim.matchups(ev.paste(roster), ev.paste(opp))
        mats.append((np.array(mu["off"]), np.array(mu["def"]), np.array(mu["speedA"]), np.array(mu["speedB"]), mu))
    base_sets = {e.species_id: lib.info(e.species_id).base for e in roster}
    out = []
    for idx in combinations(range(len(roster)), min(size, len(roster))):
        members = [roster[i] for i in idx]
        if sum(e.is_mega for e in members) > rules.gimmicks.max_mega_per_battle:
            continue
        s = float(np.mean([subset_score(idx, o, d, sa, sb) for o, d, sa, sb, _ in mats])) if mats else 0.0
        q = float(np.mean([quality[e.species_id] for e in members]))
        sets = [base_sets[e.species_id] for e in members]
        syn, roles = _synergy(sets)
        out.append((s + 0.6 * q + syn, idx, roles, sets))
    out.sort(key=lambda x: -x[0])
    comps = []
    for score, idx, roles, sets in out[:top]:
        members = [roster[i] for i in idx]
        leads = _leads(members, sets, idx, mats)
        comps.append(Composition(members, score, leads, [a["name"] for a in detect(sets)], roles))
    return comps


def _leads(members, sets, idx, mats) -> list[PoolEntry]:
    def lead_value(k):
        i = idx[k]
        pressure = np.mean([np.minimum(o[i], 1).mean() for o, *_ in mats]) if mats else 0
        mv = {to_id(m) for m in sets[k].moves}
        return pressure + 0.3 * ("fakeout" in mv) + 0.25 * bool(mv & SPEED_CONTROL) + 0.15 * bool(mv & REDIRECT)
    order = sorted(range(len(members)), key=lambda k: -lead_value(k))
    return [members[k] for k in order[:2]]


def simulate(ev: Evaluator, roster: list[PoolEntry], comp: Composition, field_rosters, games: int = 20,
             agent: str = "lite") -> Composition:
    """Plays the 4 (as the whole brought team) vs each field roster's chosen bring-6 (they pick 4)."""
    wins = n = 0
    for name, opp in field_rosters:
        _, theirs = ev.bring(roster, opp)
        lead_first = comp.leads + [e for e in comp.members if e not in comp.leads]
        m = ev.match(roster, opp, name=name, games=games, agent_me=AGENTS[agent], agent_opp=AGENTS[agent],
                     bring_me=lead_first, bring_opp=theirs, seed=7)
        comp.per_opp[name] = m.p_game
        wins += m.p_game * m.games
        n += m.games
    comp.sim_win = wins / n if n else None
    comp.sim_ci = wilson(wins, n)
    comp.sim_games = n
    return comp
