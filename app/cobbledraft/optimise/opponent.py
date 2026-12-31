"""Opponent analysis: what to bring, how to lead, and how likely we are to win - with the numbers.

Team preview is a simultaneous game: we pick 6 of our roster while they pick 6 of theirs.
We take our top-N and their top-M bring options (static screen), simulate every pairing,
and solve the N x M payoff matrix for a Nash equilibrium (mixed strategy over our brings).
"""
from __future__ import annotations

from dataclasses import dataclass, field

import numpy as np

from ..analysis.stats import best_of, solve_matrix_game, wilson
from ..data.dex import to_id
from ..data.legality import PokemonSet
from ..data.pool import PoolEntry
from .bring import choose_bring
from .evaluate import Evaluator, MatchResult
from .roster import AGENTS


def sets_to_pool(sets: list[PokemonSet], entries: list[PoolEntry]) -> tuple[list[PoolEntry], dict[str, PokemonSet], list[str]]:
    """Map pasted sets to pool entries (mega stone decides the mega entry). Returns roster, overrides, unknown."""
    roster, overrides, unknown = [], {}, []
    for s in sets:
        cands = [e for e in entries if e.party_id == s.species or e.species_id == s.species]
        if not cands:
            unknown.append(s.species)
            continue
        mega = [e for e in cands if e.mega_stone and e.mega_stone == to_id(s.item)]
        e = mega[0] if mega else next((e for e in cands if not e.is_mega), cands[0])
        roster.append(e)
        overrides[e.species_id] = PokemonSet(species=e.species_id, item=s.item, ability=s.ability, moves=s.moves,
                                             nature=s.nature, evs=s.evs, ivs=s.ivs)
    return roster, overrides, unknown


@dataclass
class OpponentAnalysis:
    my_options: list[list[PoolEntry]]
    their_options: list[list[PoolEntry]]
    payoff: np.ndarray                     # game win prob, my option x their option
    games_per_cell: int
    mix: np.ndarray                        # Nash mix over my options
    their_mix: np.ndarray
    value: float                           # equilibrium game win prob
    robust_idx: int                        # maximin pure choice
    deep: list[MatchResult] = field(default_factory=list)   # chosen bring vs each of their options (strong agent)
    threats: list[dict] = field(default_factory=list)
    answers: list[dict] = field(default_factory=list)
    speed: list[dict] = field(default_factory=list)
    k: int = 6                             # how many we choose per option (6 = bring, 4 = team-preview pick)
    leads: list[dict] = field(default_factory=list)  # lead pairs of the chosen option, from the simulated games


def lead_stats(results: list[dict]) -> list[dict]:
    """Win rate per lead pair of side A over simulated games (per-game 'brought.a.leads')."""
    agg: dict[tuple, list[float]] = {}
    for g in results:
        lead = tuple(sorted((g.get("brought") or {}).get("a", {}).get("leads") or []))
        if len(lead) < 2:
            continue
        w = 1.0 if g.get("winner") == "a" else 0.5 if g.get("winner") == "tie" else 0.0
        agg.setdefault(lead, []).append(w)
    out = [{"pair": list(k), "games": len(v), "win": float(np.mean(v)), "ci": wilson(sum(v), len(v))} for k, v in agg.items()]
    return sorted(out, key=lambda d: (-d["games"], -d["win"]))


def analyse(ev: Evaluator, mine: list[PoolEntry], theirs: list[PoolEntry], opp_sets: dict | None = None,
            my_sets: dict | None = None, n_mine: int = 4, n_theirs: int = 3, games: int = 30,
            deep_games: int = 60, agent: str = "lite", deep_agent: str = "search", log=print,
            k: int | None = None) -> OpponentAnalysis:
    """k=None: choose which 6 to bring from the roster. k=rules.battle.pick with 6 v 6: team preview (which 4)."""
    rules = ev.rules
    k = k or rules.battle.bring
    mu = ev.sim.matchups(ev.paste(mine, my_sets), ev.paste(theirs, opp_sets))
    my_opts = [b for b, _ in choose_bring(mine, mu, rules, k=k, top=n_mine)]
    mu_t = {"off": np.array(mu["def"]).T.tolist(), "def": np.array(mu["off"]).T.tolist(),
            "speedA": mu["speedB"], "speedB": mu["speedA"]}
    their_opts = [b for b, _ in choose_bring(theirs, mu_t, rules, k=k, top=n_theirs)]

    P = np.zeros((len(my_opts), len(their_opts)))
    for i, a in enumerate(my_opts):
        for j, b in enumerate(their_opts):
            m = ev.match(mine, theirs, games=games, agent_me=AGENTS[agent], agent_opp=AGENTS[agent],
                         bring_me=a, bring_opp=b, opp_sets=opp_sets, my_sets=my_sets, seed=31 * i + j)
            P[i, j] = m.p_game
            log(f"option {i + 1} ({'/'.join(e.name for e in a)}) vs their option {j + 1}: {m.p_game:.0%}")
    x, y, v = solve_matrix_game(P)
    robust = int(np.argmax(P.min(axis=1)))

    chosen = my_opts[int(np.argmax(x))]
    deep = []
    for j, b in enumerate(their_opts):
        if y[j] < 0.05 and j > 0:
            continue
        deep.append(ev.match(mine, theirs, name=f"their option {j + 1}", games=deep_games,
                             agent_me=AGENTS[deep_agent], agent_opp=AGENTS[deep_agent], bring_me=chosen,
                             bring_opp=b, opp_sets=opp_sets, my_sets=my_sets, seed=1000 + j, keep_logs=2))
        log(f"deep check vs their option {j + 1}: {deep[-1].p_game:.0%}")

    # static feedback from the damage matrix
    off, deff = np.array(mu["off"]), np.array(mu["def"])
    threats = []
    for j, t in enumerate(theirs):
        ohko = [mine[i].name for i in range(len(mine)) if deff[i, j] >= 1.0]
        twohko = [mine[i].name for i in range(len(mine)) if 0.5 <= deff[i, j] < 1.0]
        best_ans = sorted(((off[i, j], mine[i].name, mu["offMove"][i][j]) for i in range(len(mine))), reverse=True)[:3]
        threats.append({"name": t.name, "ohkos": ohko, "twohkos": twohko, "speed": mu["speedB"][j],
                        "answers": [(n, f"{d:.0%}", mv) for d, n, mv in best_ans]})
    threats.sort(key=lambda t: -(len(t["ohkos"]) * 2 + len(t["twohkos"])))
    speed = sorted([{"side": "me", "name": e.name, "spe": s} for e, s in zip(mine, mu["speedA"])] +
                   [{"side": "opp", "name": e.name, "spe": s} for e, s in zip(theirs, mu["speedB"])],
                   key=lambda d: -d["spe"])
    leads = lead_stats([g for m in deep if m.sim for g in m.sim.results])
    return OpponentAnalysis(my_opts, their_opts, P, games, x, y, v, robust, deep, threats, speed=speed, k=k, leads=leads)


def analysis_json(a: OpponentAnalysis, rules) -> dict:
    """Structured summary for the UI."""
    ci = int(np.argmax(a.mix))
    return {
        "k": a.k, "chosen": ci, "robust": a.robust_idx, "games": a.games_per_cell,
        "value": float(a.value), "valueBo": float(best_of(a.value, rules.battle.best_of)), "bestOf": rules.battle.best_of,
        "mine": [{"names": [e.name for e in o], "mix": float(a.mix[i]), "row": [float(v) for v in a.payoff[i]],
                  "worst": float(a.payoff[i].min())} for i, o in enumerate(a.my_options)],
        "theirs": [{"names": [e.name for e in o], "mix": float(a.their_mix[j])} for j, o in enumerate(a.their_options)],
        "deep": [{"vs": m.bring_opp, "p": m.p_game, "ci": list(m.ci), "games": m.games} for m in a.deep],
        "leads": a.leads,
    }


def report(a: OpponentAnalysis, mine, theirs, rules, lib, title: str, my_sets: dict | None = None) -> str:
    from ..data.sets import export_team
    from ..reports.report import match_section, pct
    from ..strategies.library import detect
    chosen_idx = int(np.argmax(a.mix))
    lines = [f"# {title}", "", "## Recommendation"]
    chosen = a.my_options[chosen_idx]
    lines.append(f"- **{'Bring' if a.k > rules.battle.pick else 'Pick'}:** {', '.join(e.name for e in chosen)}")
    if a.leads:
        ld = a.leads[0]
        lines.append(f"- **Lead (most used by the AI in the deep check):** {' + '.join(ld['pair'])} - won {pct(ld['win'])} of {ld['games']}")
    lines.append(f"- Equilibrium game win probability: **{pct(a.value)}** -> Bo{rules.battle.best_of}: **{pct(best_of(a.value, rules.battle.best_of))}**")
    if len([p for p in a.mix if p > 0.05]) > 1:
        lines.append("- Mixed strategy across games (game theory, keeps you unpredictable): " +
                     "; ".join(f"option {i + 1}: {p:.0%}" for i, p in enumerate(a.mix) if p > 0.05))
    if a.robust_idx != chosen_idx:
        lines.append(f"- Safest single bring (best worst case): option {a.robust_idx + 1}")
    lines += ["", f"## {'Bring' if a.k > rules.battle.pick else 'Pick-4'} options vs their likely {'brings' if a.k > rules.battle.pick else 'picks'} (game win %)", ""]
    hdr = "| Our option | " + " | ".join(f"Their opt {j + 1}" for j in range(len(a.their_options))) + " | Worst |"
    lines += [hdr, "|---|" + "---:|" * (len(a.their_options) + 1)]
    for i, o in enumerate(a.my_options):
        lines.append(f"| {i + 1}: {', '.join(e.name for e in o)} | " +
                     " | ".join(pct(v) for v in a.payoff[i]) + f" | {pct(a.payoff[i].min())} |")
    lines.append("")
    for j, o in enumerate(a.their_options):
        lines.append(f"- Their option {j + 1} (est. likelihood {a.their_mix[j]:.0%}): {', '.join(e.name for e in o)}")
    lines.append(f"\n_{a.games_per_cell} simulated games per cell with the `lite` search agent; ±{pct((wilson(a.games_per_cell / 2, a.games_per_cell)[1] - 0.5))} margin per cell._")
    lines += ["", "## Deep check of the recommendation (strong search agent)"]
    for m in a.deep:
        lines += [match_section(m, f"vs {m.opponent}: {', '.join(m.bring_opp)}"), ""]
    lines += ["## Threats (from damage calcs)", "| Their Pokémon | Speed | OHKOs our | 2HKOs our | Our best answers |", "|---|---:|---|---|---|"]
    for t in a.threats:
        lines.append(f"| {t['name']} | {t['speed']} | {', '.join(t['ohkos']) or '-'} | {', '.join(t['twohkos']) or '-'} | " +
                     "; ".join(f"{n} {d} ({mv})" for n, d, mv in t["answers"]) + " |")
    lines += ["", "## Speed tiers (level 50, with set EVs/nature)", "| Pokémon | Side | Speed |", "|---|---|---:|"]
    for s in a.speed:
        lines.append(f"| {s['name']} | {'**us**' if s['side'] == 'me' else 'them'} | {s['spe']} |")
    their_sets = lib.team([e.species_id for e in theirs])
    arch = detect(their_sets)
    if arch:
        lines += ["", "## Their likely game plans"]
        for x in arch:
            lines.append(f"- **{x['name']}** via {', '.join(x['members'])}. Counter-play: {', '.join(x['counters'])}")
    lines += ["", "## Our sets for this match", "```", export_team(lib.team([e.species_id for e in chosen], overrides=my_sets), lib.dex), "```"]
    return "\n".join(lines)
