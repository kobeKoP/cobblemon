"""Markdown reports with the numbers behind every claim."""
from __future__ import annotations

import datetime as dt
import json
from pathlib import Path

import numpy as np

from ..analysis.stats import best_of, wilson
from ..data.dex import get_dex
from ..data.sets import SetLibrary, export_team
from ..optimise.evaluate import GauntletResult, MatchResult
from ..paths import ROOT
from ..strategies.library import detect, lead_stats, pick_stats

REPORT_DIR = ROOT / "reports"


def pct(x: float) -> str:
    return f"{100 * x:.1f}%"


def roster_table(roster, lib: SetLibrary) -> str:
    dex = get_dex()
    rows = ["| Pts | Pokémon | Types | Spe | Usage (ladder 1760+) | Set source |", "|---:|---|---|---:|---:|---|"]
    for e in sorted(roster, key=lambda e: -e.points):
        s = dex.species[e.species_id]
        info = lib.info(e.species_id)
        rows.append(f"| {e.points} | {e.name} | {'/'.join(s['types'])} | {s['baseStats']['spe']} | "
                    f"{pct(lib.viability(e.species_id))} | {info.source.split(':')[0]} |")
    return "\n".join(rows)


def match_section(m: MatchResult, title: str | None = None) -> str:
    out = [f"### {title or m.opponent}",
           f"- **Game win rate: {pct(m.p_game)}** (95% CI {pct(m.ci[0])} – {pct(m.ci[1])}, {m.games} games)",
           f"- **Bo5 win probability: {pct(m.p_bo)}** (range {pct(best_of(m.ci[0]))} – {pct(best_of(m.ci[1]))})",
           f"- Bring: {', '.join(m.bring_me)}",
           f"- Their likely bring: {', '.join(m.bring_opp)}"]
    if m.sim and m.sim.results:
        ls = lead_stats(m.sim.results, "a", min_games=max(3, m.games // 20))
        if ls:
            out.append("- Leads that worked (sim):")
            for l in ls[:4]:
                out.append(f"  - {' + '.join(l['leads'])}: {pct(l['win'])} over {l['games']} games")
        th = pick_stats(m.sim.results, "b", min_games=max(3, m.games // 20))
        if th:
            worst = sorted(th, key=lambda x: -x["win_when_picked"])[:3]
            out.append("- Their most dangerous picks (their win rate when picked): " +
                       ", ".join(f"{t['name']} {pct(t['win_when_picked'])}" for t in worst))
    return "\n".join(out)


def roster_report(roster, result: GauntletResult, lib: SetLibrary, title: str, method: str,
                  alternatives: list | None = None) -> str:
    sets = lib.team([e.species_id for e in roster])
    archetypes = detect(sets)
    lo, hi = result.game_ci()
    lines = [
        f"# {title}",
        f"_Generated {dt.datetime.now():%Y-%m-%d %H:%M}_",
        "",
        "## Verdict",
        f"- Roster cost: **{sum(e.points for e in roster)}** points, {len(roster)} Pokémon",
        f"- Average Bo5 win probability vs the simulated field: **{pct(result.mean_bo)}**; worst matchup: **{pct(result.worst_bo)}**",
        f"- Game win rate over all {result.games} simulated games: **{pct(result.mean_game)}** (95% CI {pct(lo)} – {pct(hi)})",
        "",
        "## Roster",
        roster_table(roster, lib),
        "",
        "## Strategies on this roster",
    ]
    for a in archetypes:
        lines.append(f"- **{a['name']}** ({', '.join(a['members'])}): {a['plan']}")
    lines += ["", "## Matchups vs the simulated field"]
    for m in result.matches:
        lines += [match_section(m), "", "<details><summary>Opponent roster sets brought</summary>", "",
                  "```", m.team_opp, "```", "</details>", ""]
    if alternatives:
        lines += ["## Runner-up rosters", "| Mean Bo5 | Worst Bo5 | Game win | Roster |", "|---:|---:|---:|---|"]
        for c in alternatives:
            lines.append(f"| {pct(c.result.mean_bo)} | {pct(c.result.worst_bo)} | {pct(c.result.mean_game)} | "
                         f"{', '.join(e.name for e in c.roster)} |")
        lines.append("")
    lines += ["## Sets (Showdown / Cobblemon paste)", "```", export_team(sets, lib.dex), "```", "",
              "## How these numbers were produced", method]
    return "\n".join(lines)


def save(name: str, markdown: str, data: dict | None = None) -> Path:
    REPORT_DIR.mkdir(exist_ok=True)
    stamp = dt.datetime.now().strftime("%Y%m%d_%H%M")
    path = REPORT_DIR / f"{stamp}_{name}.md"
    path.write_text(markdown, encoding="utf-8")
    if data is not None:
        path.with_suffix(".json").write_text(json.dumps(data, indent=1, default=str), encoding="utf-8")
    return path
