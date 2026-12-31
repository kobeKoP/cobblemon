"""cobbledraft command line."""
from __future__ import annotations

from pathlib import Path

import numpy as np
import typer
from rich.console import Console
from rich.table import Table

from .analysis.stats import best_of, wilson
from .data.dex import get_dex, to_id
from .data.legality import check_roster
from .data.pool import load_pool
from .data.rules import load_rules

app = typer.Typer(no_args_is_help=True, help="Cobblemon draft league team optimiser")
con = Console()

TOURNAMENT = typer.Option("season4", "--tournament", "-t", help="folder under config/tournaments")


@app.command()
def pool(tournament: str = TOURNAMENT, top: int = 400, search: str = ""):
    """Show the draftable pool (from the tournament's CSV) mapped to engine species."""
    rules = load_rules(tournament)
    entries, unmapped = load_pool(rules)
    dex = get_dex()
    t = Table(title=f"{rules.name}: {len(entries)} draftable")
    for col in ["pts", "name", "engine id", "types", "BST", "spe", "mega", "line"]:
        t.add_column(col)
    rows = sorted(entries, key=lambda e: (-e.points, e.name))
    if search:
        rows = [e for e in rows if search.lower() in e.name.lower()]
    for e in rows[:top]:
        s = dex.species[e.species_id]
        t.add_row(str(e.points), e.name, e.species_id, "/".join(s["types"]), str(sum(s["baseStats"].values())),
                  str(s["baseStats"]["spe"]), e.mega_stone or "", e.line)
    con.print(t)
    if unmapped:
        con.print(f"[red]Unmapped CSV names (add to name_overrides.yaml): {unmapped}")


@app.command("check-roster")
def check_roster_cmd(names: list[str], tournament: str = TOURNAMENT):
    """Check a roster (CSV names) against budget, size and species clause."""
    rules = load_rules(tournament)
    entries, _ = load_pool(rules)
    by_name = {to_id(e.name): e for e in entries}
    roster, missing = [], []
    for n in names:
        e = by_name.get(to_id(n))
        (roster.append(e) if e else missing.append(n))
    if missing:
        con.print(f"[red]Not in pool: {missing}")
    problems = check_roster(roster, rules)
    con.print(f"points: {sum(e.points for e in roster)}/{rules.draft.budget}, size {len(roster)}")
    con.print("[green]LEGAL" if not problems else "[red]" + "\n".join(problems))


@app.command()
def sim(team_a: Path, team_b: Path, games: int = 200, agent_a: str = "greedy", agent_b: str = "greedy",
        tournament: str = TOURNAMENT, logs: int = 0, seed: int = 0):
    """Simulate two Showdown-paste teams against each other and report win rate with a 95% CI."""
    from .sim.client import SimClient
    rules = load_rules(tournament)
    with SimClient() as sc:
        r = sc.run(rules.engine.format_id, team_a.read_text(encoding="utf-8"), team_b.read_text(encoding="utf-8"),
                   games=games, agent_a=agent_a, agent_b=agent_b, keep_logs=logs, seed_base=seed)
    lo, hi = wilson(r.wins_a + 0.5 * r.ties, r.games)
    p = r.score_a
    con.print(f"{team_a.stem} ({agent_a}) vs {team_b.stem} ({agent_b}): {r.games} games")
    con.print(f"  game win rate A: [bold]{p:.1%}[/] (95% CI {lo:.1%} – {hi:.1%}), ties {r.ties}, avg turns {r.avg_turns:.1f}")
    con.print(f"  Bo{rules.battle.best_of} win probability A: [bold]{best_of(p, rules.battle.best_of):.1%}[/] "
              f"(range {best_of(lo, rules.battle.best_of):.1%} – {best_of(hi, rules.battle.best_of):.1%})")
    if r.errors:
        con.print(f"[yellow]engine warnings: {r.errors[:3]}")
    for i, log in enumerate(r.logs):
        out = Path(f"replay_{team_a.stem}_vs_{team_b.stem}_{i}.log")
        out.write_text(log, encoding="utf-8")
        con.print(f"  log saved: {out}")


METHOD = """- Battles are played in the Pokémon Showdown engine (Gen 9 mechanics, the same engine family Cobblemon uses), 4v4 doubles, level 50, from bring-6, with the tournament clauses.
- Players are AI agents: `lite`/`search` = simultaneous-move search (each turn: clone the battle, simulate candidate move pairs, solve the payoff matrix for a Nash-equilibrium mix). Both sides use the same agent, so differences come from the teams.
- Opponents are rosters drafted by simulated drafters around this roster (they can't own its Pokémon), maximising ladder-usage quality under the 90-point budget.
- Sets come from Smogon ladder usage (Champions VGC, rating 1760+), stat points converted to EVs; item clause solved as an assignment problem.
- Every win rate has a 95% Wilson confidence interval; Bo5 probability assumes independent games.
- Limits: AI is not pro level, opponents' sets are visible to the AI (omniscient), and Cobblemon-specific mechanic differences are not modelled."""


def _load(tournament: str):
    from .data.sets import SetLibrary
    rules = load_rules(tournament)
    entries, _ = load_pool(rules)
    return rules, entries, SetLibrary(rules, entries)


def _names_to_entries(names: list[str], entries) -> list:
    by_name = {to_id(e.name): e for e in entries}
    by_sid = {e.species_id: e for e in entries}
    out = []
    for n in names:
        e = by_name.get(to_id(n)) or by_sid.get(to_id(n))
        if e is None:
            raise typer.BadParameter(f"'{n}' is not in the draft pool")
        out.append(e)
    return out


@app.command()
def optimise(tournament: str = TOURNAMENT, candidates: int = 150, quick: bool = False, seed: int = 0,
             must: list[str] = typer.Option([], help="Pokémon that must be on the roster (e.g. already drafted)"),
             exclude: list[str] = typer.Option([], help="Pokémon that are unavailable (taken by others)"),
             meta_field: bool = typer.Option(True, help="also test every candidate vs strong ladder-meta rosters and previous winners")):
    """Search for the best roster under the rules and prove it by simulation. Writes a report to reports/."""
    import time
    from .optimise.evaluate import Evaluator
    from .optimise.roster import RosterOptimiser
    from .reports.report import roster_report, save
    from .sim.client import SimClient
    rules, entries, lib = _load(tournament)
    t0 = time.time()
    log = lambda m: con.print(f"[dim]{time.time() - t0:6.0f}s[/] {m}")
    rounds = [(4, 8, "greedy"), (2, 12, "lite")] if quick else [(10, 12, "lite"), (4, 30, "lite"), (2, 60, "search")]
    with SimClient() as sc:
        ev = Evaluator(rules, lib, sc)
        opt = RosterOptimiser(rules, entries, ev, seed=seed, log=log,
                              must_have=_names_to_entries(must, entries),
                              exclude={e.species_id for e in _names_to_entries(exclude, entries)})
        seeds, extra = [], []
        if meta_field:
            import json
            from .optimise.league import meta_rosters
            from .paths import ROOT
            ex = {e.species_id for e in _names_to_entries(exclude, entries)}
            metas = [r for r in meta_rosters(entries, rules, opt.quality) if not ({e.species_id for e in r} & ex)]
            extra = [(f"ladder-meta {i}", r) for i, r in enumerate(metas, 1)]
            prev = sorted((ROOT / "reports").glob("*_best_roster.json"))
            if prev:
                data = json.loads(prev[-1].read_text(encoding="utf-8"))
                extra.append(("previous best", _names_to_entries(data["roster"], entries)))
            seeds = [r for _, r in extra]
            log(f"strong field: {len(extra)} fixed rosters added to every candidate's gauntlet")
        best = opt.run(n_candidates=40 if quick else candidates, rounds=rounds, seeds=seeds, strong=extra)
    top = best[0]
    md = roster_report(top.roster, top.result, lib, f"Best roster - {rules.name}", METHOD, alternatives=best[1:])
    path = save("best_roster", md, {"roster": [e.name for e in top.roster],
                                     "alternatives": [[e.name for e in c.roster] for c in best[1:]],
                                     "mean_bo": top.result.mean_bo, "worst_bo": top.result.worst_bo})
    con.print(f"[green]Best roster ({top.points} pts):[/] {', '.join(e.name for e in top.roster)}")
    con.print(f"mean Bo5 {top.result.mean_bo:.1%}, worst {top.result.worst_bo:.1%}")
    con.print(f"report: {path}")


def _read_team(spec: str, entries, tournament_folder: Path):
    """spec = comma-separated pool names, or a file: Showdown paste (.txt) or YAML list of names."""
    from .data.sets import import_paste
    from .optimise.opponent import sets_to_pool
    path = Path(spec)
    if not path.exists() and (tournament_folder / spec).exists():
        path = tournament_folder / spec
    if path.exists():
        text = path.read_text(encoding="utf-8")
        if path.suffix in (".yaml", ".yml"):
            import yaml
            return _names_to_entries(yaml.safe_load(text), entries), None
        if "\n-" in text or "Ability:" in text:
            roster, overrides, unknown = sets_to_pool(import_paste(text), entries)
            if unknown:
                con.print(f"[yellow]Not in pool (ignored): {unknown}")
            return roster, overrides
        spec = text.replace("\n", ",")
    return _names_to_entries([n.strip() for n in spec.split(",") if n.strip()], entries), None


@app.command("analyse-opponent")
def analyse_opponent(opp: str = typer.Argument(..., help="opponent: comma-separated names, paste .txt, or names file"),
                     me: str = typer.Option("my_roster.yaml", help="our roster (same formats)"),
                     tournament: str = TOURNAMENT, games: int = 30, deep_games: int = 60, name: str = "opponent"):
    """Best bring-6, leads, threats and win probability vs a specific opponent."""
    from .optimise.evaluate import Evaluator
    from .optimise.opponent import analyse, report
    from .reports.report import save
    from .sim.client import SimClient
    rules, entries, lib = _load(tournament)
    mine, my_sets = _read_team(me, entries, rules.folder)
    theirs, opp_sets = _read_team(opp, entries, rules.folder)
    con.print(f"us: {', '.join(e.name for e in mine)}\nthem: {', '.join(e.name for e in theirs)}")
    with SimClient() as sc:
        ev = Evaluator(rules, lib, sc)
        a = analyse(ev, mine, theirs, opp_sets=opp_sets, my_sets=my_sets, games=games, deep_games=deep_games,
                    log=lambda m: con.print(f"[dim]{m}"))
    md = report(a, mine, theirs, rules, lib, f"Match plan vs {name}")
    path = save(f"vs_{to_id(name)}", md)
    best = a.my_options[int(a.mix.argmax())]
    con.print(f"[green]Bring:[/] {', '.join(e.name for e in best)}  |  equilibrium game win {a.value:.0%}")
    con.print(f"report: {path}")


@app.command()
def draft(tournament: str = TOURNAMENT, candidates: int = 15, rollouts: int = 6, seed: int = 0):
    """Live draft assistant: best next pick given draft_state.yaml (Monte Carlo over the rest of the draft)."""
    from .optimise.draft_assistant import load_state, recommend, whose_turn
    from .optimise.evaluate import Evaluator
    from .optimise.roster import RosterOptimiser
    from .sim.client import SimClient
    rules, entries, lib = _load(tournament)
    state = load_state(rules, entries)
    turn = whose_turn(state, rules)
    mine = state.picks[state.my_seat]
    con.print(f"picks so far: {state.total_picks}; my roster: {', '.join(e.name for e in mine) or '-'} "
              f"({sum(e.points for e in mine)}/{rules.draft.budget} pts)")
    if turn is not None and turn != state.my_seat:
        con.print(f"[yellow]Note: by snake order it is seat {turn + 1}'s turn; showing what I would pick next anyway.")
    with SimClient() as sc:
        ev = Evaluator(rules, lib, sc)
        opt = RosterOptimiser(rules, entries, ev, seed=seed, log=lambda m: None)
        recs = recommend(opt, state, n_candidates=candidates, rollouts=rollouts, seed=seed,
                         log=lambda m: con.print(f"[dim]{m}"))
    t = Table(title="Recommended next picks (expected final-roster strength)")
    for c in ["#", "Pokémon", "pts", "score", "±sd", "ladder usage"]:
        t.add_column(c)
    for i, r in enumerate(recs[:10], 1):
        t.add_row(str(i), r.entry.name, str(r.entry.points), f"{r.mean:.3f}", f"{r.sd:.3f}",
                  f"{lib.viability(r.entry.species_id):.1%}")
    con.print(t)
    best = recs[0]
    con.print(f"[green]Pick: {best.entry.name}[/]  (if taken: {', '.join(r.entry.name for r in recs[1:4])})")
    con.print(f"likely final roster: {', '.join(e.name for e in best.example_roster)}")


@app.command()
def league(tournament: str = TOURNAMENT, games: int = 30, agent: str = "lite",
           report_json: Path = typer.Option(None, help="best_roster json from `optimise` (default: latest)"),
           extra: list[str] = typer.Option([], help="extra roster as comma-separated names (repeatable)")):
    """Round-robin league: optimised rosters vs ladder-meta rosters, rated with Bradley-Terry (Elo scale)."""
    import json
    from .optimise.draftsim import quality_model
    from .optimise.evaluate import Evaluator
    from .optimise.league import league_markdown, meta_rosters, round_robin
    from .paths import ROOT
    from .reports.report import save
    from .sim.client import SimClient
    rules, entries, lib = _load(tournament)
    named = []
    if report_json is None:
        files = sorted((ROOT / "reports").glob("*_best_roster.json"))
        report_json = files[-1] if files else None
    if report_json:
        data = json.loads(Path(report_json).read_text(encoding="utf-8"))
        named.append(("Optimised #1", _names_to_entries(data["roster"], entries)))
        for i, alt in enumerate(data.get("alternatives", [])[:3], 2):
            named.append((f"Optimised #{i}", _names_to_entries(alt, entries)))
    for i, r in enumerate(meta_rosters(entries, rules, quality_model(entries, lib)), 1):
        named.append((f"Ladder-meta {i}", r))
    for i, spec in enumerate(extra, 1):
        named.append((f"Extra {i}", _names_to_entries([n.strip() for n in spec.split(",")], entries)))
    if len(named) < 2:
        raise typer.BadParameter("need at least two rosters (run optimise first or pass --extra)")
    with SimClient() as sc:
        res = round_robin(Evaluator(rules, lib, sc), named, games=games, agent=agent, log=lambda m: con.print(f"[dim]{m}"))
    md = f"# Round-robin league ({agent} agent, {games} games per pairing)\n\n" + league_markdown(res)
    path = save("league", md)
    for r in res.table():
        con.print(f"{r['name']:<16} Elo {r['elo']:6.0f}  win {r['win']:.1%}  CI {r['ci'][0]:.0%}-{r['ci'][1]:.0%}")
    con.print(f"report: {path}")


manual_app = typer.Typer(help="Hand-offs to Claude for things that can't be computed (export prompt -> paste answer back)")
app.add_typer(manual_app, name="manual")


@manual_app.command("export-sets")
def manual_export_sets(tournament: str = TOURNAMENT, names: list[str] = typer.Option([], help="specific Pokémon")):
    """Write a prompt asking Claude for sets (default: Pokémon without usage data)."""
    from .manual.handoff import export_sets_prompt
    rules, entries, lib = _load(tournament)
    con.print(f"prompt written: {export_sets_prompt(lib, names=names or None)} - paste it into Claude, save the reply as a .txt")


@manual_app.command("import-sets")
def manual_import_sets(paste_file: Path, tournament: str = TOURNAMENT, name: str = "claude_sets"):
    """Validate Claude's reply (Showdown paste) and store it as manual sets for this tournament."""
    from .manual.handoff import import_sets
    rules, entries, lib = _load(tournament)
    dest, problems = import_sets(lib, paste_file, name)
    if problems:
        con.print("[red]Not imported, fix these first:\n" + "\n".join(problems))
    else:
        con.print(f"[green]imported -> {dest} (used with top priority from now on)")


@manual_app.command("export-gameplan")
def manual_export_gameplan(report: Path):
    """Turn a simulation report into a prompt for a written game plan."""
    from .manual.handoff import export_gameplan_prompt
    con.print(f"prompt written: {export_gameplan_prompt(report)}")


@app.command()
def selfplay(tournament: str = TOURNAMENT, iterations: int = 2, candidates: int = 120, league_games: int = 40,
             league_agent: str = "search", seed: int = 0):
    """Best-response iteration: optimise against the strongest known rosters, add the winner to the
    pool of strong rosters, repeat; finish with a round-robin league (Bradley-Terry Elo) to pick the champion."""
    import json
    import time
    from .optimise.draftsim import quality_model
    from .optimise.evaluate import Evaluator
    from .optimise.league import league_markdown, meta_rosters, round_robin
    from .optimise.roster import Candidate, RosterOptimiser
    from .reports.report import roster_report, save
    from .sim.client import SimClient
    rules, entries, lib = _load(tournament)
    t0 = time.time()
    log = lambda m: con.print(f"[dim]{time.time() - t0:6.0f}s[/] {m}")
    population = [(f"Ladder-meta {i}", r) for i, r in enumerate(meta_rosters(entries, rules, quality_model(entries, lib)), 1)]
    with SimClient() as sc:
        ev = Evaluator(rules, lib, sc)
        for it in range(1, iterations + 1):
            log(f"=== iteration {it}: optimising against {len(population)} strong rosters + bot-drafted fields ===")
            opt = RosterOptimiser(rules, entries, ev, seed=seed + it, log=log)
            best = opt.run(n_candidates=candidates, strong=population, seeds=[r for _, r in population],
                           rounds=[(10, 12, "lite"), (4, 30, "lite"), (2, 50, "lite")])
            keys = {Candidate(r).key for _, r in population}
            new = [c for c in best if c.key not in keys]
            if not new:
                log("no new roster beat the strong pool - converged")
                break
            population.append((f"Iter{it} best", new[0].roster))
            log(f"added: {', '.join(e.name for e in new[0].roster)}")
        log("=== final league ===")
        res = round_robin(ev, population, games=league_games, agent=league_agent, log=log)
        table = res.table()
        champ_name = table[0]["name"]
        champ = dict(population)[champ_name]
        log(f"champion: {champ_name}; checking it against bot-drafted fields")
        opt = RosterOptimiser(rules, entries, ev, seed=seed)
        field = opt.opponents_for(champ, seed=777)
        g = ev.gauntlet(champ, field + [(n, r) for n, r in population if n != champ_name], games=60,
                        agent={"name": "search", "k": 6, "kOpp": 6}, seed=99)
    md = roster_report(champ, g, lib, f"Champion roster (self-play) - {rules.name}", METHOD)
    md = md.replace("## Matchups vs the simulated field",
                    "## League (round robin, Bradley-Terry Elo)\n\n" + league_markdown(res) + "\n\n## Matchups vs the simulated field")
    path = save("champion_roster", md, {"roster": [e.name for e in champ], "league": table,
                                        "population": {n: [e.name for e in r] for n, r in population}})
    for r in table:
        con.print(f"{r['name']:<16} Elo {r['elo']:6.0f}  win {r['win']:.1%}  CI {r['ci'][0]:.0%}-{r['ci'][1]:.0%}")
    con.print(f"[green]Champion ({champ_name}):[/] {', '.join(e.name for e in champ)}")
    con.print(f"report: {path}")


@app.command()
def teams(tournament: str = TOURNAMENT, seat: int = typer.Option(0, help="your draft seat (1-based); 0 = from draft_state.yaml"),
          candidates: int = typer.Option(60, help="candidate rosters per archetype optimisation"),
          screen_games: int = 24, screen_agent: str = typer.Option("lite_v1", help="fast AI for screening (audit: same strength as lite, 2.5x faster)"), final: int = 8, final_games: int = 40, final_agent: str = "pro",
          field_games: int = 16, comp_games: int = 12, use_draft_state: bool = False, skip_archetypes: bool = False):
    """Big simulation: build a catalogue of strong, different rosters and rank them (UI: Team catalogue)."""
    import datetime as _dt
    import json as _json
    import time as _time

    from .data.sets import export_team
    from .optimise.compositions import compositions
    from .optimise.draft_assistant import load_state
    from .optimise.draftsim import quality_model, simulate_draft
    from .optimise.evaluate import Evaluator
    from .optimise.league import meta_rosters, round_robin
    from .optimise.roster import AGENTS, RosterOptimiser
    from .reports.library import strong_rosters
    from .sim.client import SimClient
    from .teams import profile as P
    from .teams.catalogue import TeamEntry, archetype_rosters, draftable_variant, summarise, to_json

    import sys as _sys
    if _sys.platform == "win32":  # keep the PC awake while this process runs (released when it exits)
        import ctypes
        ctypes.windll.kernel32.SetThreadExecutionState(0x80000000 | 0x00000001 | 0x00000002)  # +DISPLAY: Modern Standby ignores SYSTEM_REQUIRED
    t0 = _time.time()
    log = lambda m: con.print(f"[dim]{_time.time() - t0:6.0f}s[/dim] {m}")  # noqa: E731
    rules, entries, lib = _load(tournament)
    dex = lib.dex
    by = {e.name: e for e in entries}
    quality = quality_model(entries, lib)
    state = load_state(rules, entries)
    seat0 = (seat - 1) if seat else state.my_seat
    taken = {k: v for k, v in state.picks.items() if v} if use_draft_state else None
    mine = list(state.picks.get(seat0, [])) if use_draft_state else []
    others = {e.species_id for k, v in state.picks.items() if k != seat0 for e in v} if use_draft_state else set()
    if use_draft_state:
        log(f"draft state: seat {seat0 + 1}, mine: {', '.join(e.name for e in mine) or '-'}; "
            f"taken by others: {len(others)}")

    def force_in(roster):
        """Make a roster fit the live draft: put my picks in (replacing same line, else weakest legal member)."""
        r = list(roster)
        for m in mine:
            if any(e.species_id == m.species_id for e in r):
                continue
            same = [e for e in r if e.line == m.line]
            pool = same or sorted([e for e in r if e not in mine], key=lambda e: quality[e.species_id])
            for x in pool:
                trial = [m if e is x else e for e in r]
                if not check_roster(trial, rules):
                    r = trial
                    break
            else:
                return None
        return r

    cands: list[tuple[str, str, list]] = []   # (label, source, roster)
    def add(label, source, roster):
        if use_draft_state:
            if any(e.species_id in others for e in roster):
                return
            fixed = force_in(roster)
            if fixed is None:
                return
            if fixed is not roster and [e.species_id for e in fixed] != [e.species_id for e in roster]:
                label, source, roster = f"{label} + my picks", f"{source}; my drafted picks put in", fixed
        key = set(e.species_id for e in roster)
        if check_roster(roster, rules) or any(set(e.species_id for e in r) == key for _, _, r in cands):
            return
        cands.append((label, source, roster))
    for r in strong_rosters():
        if all(n in by for n in r.names):
            add(r.name, f"earlier run ({r.source})", [by[n] for n in r.names])
    for i, m in enumerate(meta_rosters(entries, rules, quality), 1):
        add(f"Ladder meta {i}", "ladder usage", m)

    with SimClient() as sim:
        ev = Evaluator(rules, lib, sim)
        if not skip_archetypes:
            log("[bold]1. one optimised roster per archetype")
            def factory(must):
                lines = {e.line for e in must}
                must = list(must) + [m for m in mine if m.line not in lines]
                return RosterOptimiser(rules, entries, ev, seed=11, must_have=must, exclude=others, log=lambda m: None)
            for aid, r in archetype_rosters(factory, entries, lib, log=log, candidates=candidates, exclude=others):
                add(f"{aid} build", f"optimised around {aid}", r)
        log(f"[bold]2. draftable variants from seat {seat0 + 1}")
        for label, src, r in list(cands):
            v = draftable_variant(rules, entries, quality, lib, r, seat0, taken=taken)
            if v:
                add(f"{label} (draftable)", f"{src}; unlikely picks swapped for backups", v)
        log(f"{len(cands)} candidate rosters")

        named = [(f"c{i}", r) for i, (_, _, r) in enumerate(cands)]
        log(f"[bold]3. screening round robin ({len(named)} rosters, {screen_agent} AI, {screen_games} games per pairing)")
        screen = round_robin(ev, named, games=screen_games, agent=screen_agent, log=log, seed=900)
        order = list(np.argsort(-screen.elo))
        top = order[:final]
        log(f"[bold]4. final round robin (top {len(top)}, {final_agent} AI, {final_games} games per pairing)")
        fin = round_robin(ev, [named[i] for i in top], games=final_games, agent=final_agent, log=log, seed=1900)

        teams_out: list[TeamEntry] = []
        names_used: set[str] = set()
        for i, (label, src, r) in enumerate(cands):
            t = TeamEntry(id=f"c{i}", name=label, roster=[e.name for e in r], source=src, points=sum(e.points for e in r),
                          screen_elo=float(screen.elo[i]), seat=seat0 + 1)
            teams_out.append(t)
        for k, i in enumerate(top):
            t = teams_out[i]
            t.finalist = True
            t.elo = float(fin.elo[k])
            w, g = fin.wins[k].sum(), int(fin.games[k].sum())
            t.win, t.win_ci, t.games = float(w / g), wilson(w, g), g
            t.vs = {teams_out[top[j]].id: float(fin.wins[k, j] / fin.games[k, j]) for j in range(len(top)) if j != k}

        log("[bold]5. field test vs bot-drafted opponents + best cores")
        field_jobs, field_idx = [], []
        comp_jobs, comp_idx = [], []
        strong_field = [(teams_out[i].id, cands[i][2]) for i in top]
        comps_by = {}
        for i in top:
            r = cands[i][2]
            opps = simulate_draft(entries, rules, quality, seed=4242, taken={seat0: r})
            opps = [o for s, o in enumerate(opps) if s != seat0][:6]
            for o in opps:
                mine, theirs = ev.bring(r, o)
                field_jobs.append({"fmt": rules.engine.format_id, "games": field_games, "agent_a": AGENTS["lite"], "agent_b": AGENTS["lite"],
                                   "team_a": export_team(lib.team([e.species_id for e in mine]), dex),
                                   "team_b": export_team(lib.team([e.species_id for e in theirs]), dex), "seed_base": 77})
                field_idx.append(i)
            others = [(n, rr) for n, rr in strong_field if n != teams_out[i].id][:5]
            comps = compositions(ev, r, others, size=rules.battle.pick, top=3)
            comps_by[i] = comps
            for ci, c in enumerate(comps):
                lead_first = c.leads + [e for e in c.members if e not in c.leads]
                for n, o in others:
                    _, theirs = ev.bring(r, o)
                    comp_jobs.append({"fmt": rules.engine.format_id, "games": comp_games, "agent_a": AGENTS["lite"], "agent_b": AGENTS["lite"],
                                      "team_a": export_team(lib.team([e.species_id for e in lead_first]), dex),
                                      "team_b": export_team(lib.team([e.species_id for e in theirs]), dex), "seed_base": 7})
                    comp_idx.append((i, ci))
        res = sim.run_many(field_jobs + comp_jobs, progress=lambda d, n: log(f"  {d}/{n} jobs") if d and d % max(1, n // 10) == 0 else None)
        fres, cres = res[:len(field_jobs)], res[len(field_jobs):]
        for i in top:
            rs = [r for r, k in zip(fres, field_idx) if k == i]
            w = sum(r.score_a * r.games for r in rs)
            g = sum(r.games for r in rs)
            t = teams_out[i]
            t.field_win, t.field_ci, t.field_games = w / g, wilson(w, g), g
            t.field_bo5 = float(np.mean([best_of(r.score_a, rules.battle.best_of) for r in rs]))
            comps = comps_by[i]
            for ci, c in enumerate(comps):
                rs = [r for r, k in zip(cres, comp_idx) if k == (i, ci)]
                w = sum(r.score_a * r.games for r in rs)
                g = sum(r.games for r in rs)
                c.sim_win, c.sim_ci, c.sim_games = w / g, wilson(w, g), g
            comps.sort(key=lambda c: -(c.sim_win or 0))
            t.comps = [{"members": [e.name for e in c.members], "leads": [e.name for e in c.leads], "score": c.score,
                        "sim_win": c.sim_win, "sim_ci": c.sim_ci, "games": c.sim_games, "roles": c.roles,
                        "archetypes": c.archetypes} for c in comps]

        log("[bold]6. names, plans, draftability")
        # finalists ranked by the final (strongest-AI) Elo, the rest by screening Elo
        rank_order = sorted(top, key=lambda i: -teams_out[i].elo) + [i for i in order if i not in top]
        for rank, i in enumerate(rank_order, 1):
            t = teams_out[i]
            r = cands[i][2]
            comps = comps_by.get(i) or compositions(ev, r, strong_field[:3], size=rules.battle.pick, top=1)
            info = summarise(dex, lib, rules, quality, r, comps, names_used)
            names_used.add(info["name"])
            t.rank = rank
            t.name, t.style, t.one_liner = info["name"], info["style"], info["one_liner"]
            t.core, t.leads, t.archetypes = info["core"], info["leads"], info["archetypes"]
            imp = P.importance_from(comps, r, quality)
            plan, _ = P.draft_plan(rules, entries, quality, r, imp, seat0, sims=200, taken=taken)
            t.draft_expected, t.draft_all = P.draftability(plan)
            con.print(f"#{rank:2d} {t.name:42s} elo {t.elo or t.screen_elo:6.0f} field {100 * (t.field_win or 0):4.0f}%"
                      f" draft {t.draft_expected:.1f}/{len(r)}  {'(final)' if t.finalist else ''}")
    meta = {"generated": _dt.datetime.now().isoformat(timespec="minutes"), "tournament": tournament, "seat": seat0 + 1,
            "screen": {"agent": screen_agent, "games": screen_games, "rosters": len(cands)},
            "final": {"agent": final_agent, "games": final_games, "rosters": len(top)},
            "field": {"agent": "lite", "games": field_games, "opponents": 6}, "comps": {"agent": "lite", "games": comp_games},
            "used_draft_state": use_draft_state}
    from .reports.report import REPORT_DIR
    REPORT_DIR.mkdir(exist_ok=True)
    out = REPORT_DIR / f"{_dt.datetime.now():%Y%m%d_%H%M}_team_catalogue.json"
    out.write_text(_json.dumps(to_json(teams_out, meta), indent=1, default=float), encoding="utf-8")
    con.print(f"catalogue: {out}  ({_time.time() - t0:.0f}s)")


@app.command("audit-ai")
def audit_ai(tournament: str = TOURNAMENT,
             agents: str = typer.Option("random,greedy,lite_v1,lite,search,pro", help="AI levels for the ladder"),
             teams: int = typer.Option(4, help="teams used for mirror matches"),
             games: int = typer.Option(20, help="games per team per AI pair"),
             puzzle_reps: int = 8,
             stability: str = typer.Option("lite,pro", help="two AI levels to compare team rankings ('' to skip)"),
             stability_games: int = 24, skip_puzzles: bool = False, skip_ladder: bool = False):
    """Audit the battle AI: tactical test suite, mirror-match strength ladder, ranking stability."""
    import json as _json

    from .analysis.audit import audit_markdown, ladder, run_puzzles, spearman, speed
    from .data.sets import export_team
    from .optimise.draftsim import quality_model
    from .optimise.evaluate import Evaluator
    from .optimise.league import meta_rosters, round_robin
    from .optimise.roster import AGENTS
    from .reports.library import strong_rosters
    from .reports.report import save
    from .sim.client import SimClient

    rules, entries, lib = _load(tournament)
    names = [a for a in agents.split(",") if a]
    specs = {a: AGENTS[a] for a in names}
    by = {e.name: e for e in entries}
    rosters = [(r.name, [by[n] for n in r.names]) for r in strong_rosters() if all(n in by for n in r.names)]
    for i, m in enumerate(meta_rosters(entries, rules, quality_model(entries, lib)), 1):
        if all(set(e.name for e in m) != set(e.name for e in r) for _, r in rosters):
            rosters.append((f"Meta {i}", m))
    puzzles = lad = speeds = stab = None
    with SimClient() as sim:
        ev = Evaluator(rules, lib, sim)
        if not skip_puzzles:
            con.print("[bold]1. tactical test suite")
            puzzles = run_puzzles({a: specs[a] for a in names if a != "random"}, reps=puzzle_reps)
            for a, res in puzzles.items():
                con.print(f"  {a:10s} {sum(r['pass'] for r in res)}/{sum(r['reps'] for r in res)}")
        if not skip_ladder:
            con.print("[bold]2. strength ladder (mirror matches)")
            mirror = []
            for _, r in rosters[:teams]:
                six, _ = ev.bring(r, r)
                mirror.append(export_team(lib.team([e.species_id for e in six]), lib.dex))
            speeds = speed(ev, mirror[0], mirror[1 % len(mirror)], specs)
            con.print("  speed (games/s): " + ", ".join(f"{a} {v:.2f}" for a, v in speeds.items()))
            lad = ladder(ev, mirror, specs, games=games, log=con.print)
            for i in np.argsort(-lad.elo):
                con.print(f"  {lad.names[i]:10s} Elo {lad.elo[i]:.0f}")
        if stability:
            a1, a2 = stability.split(",")
            con.print(f"[bold]3. ranking stability {a1} vs {a2} over {len(rosters)} rosters")
            res = [round_robin(ev, rosters, games=stability_games, agent=a, log=con.print, seed=300) for a in (a1, a2)]
            e1, e2 = res[0].elo, res[1].elo
            top3 = len(set(np.argsort(-e1)[:3]) & set(np.argsort(-e2)[:3]))
            stab = {"names": res[0].names, "agents": [a1, a2], "games": stability_games, "elo": [e1.tolist(), e2.tolist()],
                    "spearman": spearman(e1, e2), "same_top": int(np.argmax(e1)) == int(np.argmax(e2)), "top3_overlap": top3}
            con.print(f"  Spearman {stab['spearman']:.2f}, same #1: {stab['same_top']}, top-3 overlap {top3}/3")
    md = audit_markdown(puzzles, lad, speeds, stab)
    data = {"puzzles": puzzles, "speeds": speeds, "stability": stab,
            "ladder": None if lad is None else {"names": lad.names, "wins": lad.wins.tolist(), "games": lad.games.tolist(),
                                                "elo": lad.elo.tolist()}}
    path = save("ai_audit", md, _json.loads(_json.dumps(data, default=float)))
    con.print(f"report: {path}")


@app.command()
def info(tournament: str = TOURNAMENT):
    """Show the loaded rules and the engine format string."""
    rules = load_rules(tournament)
    con.print(rules.model_dump(exclude={"folder"}))
    con.print(f"engine format: {rules.engine.format_id}")



@app.command()
def contingency(tournament: str = TOURNAMENT, seat: int = typer.Option(0, help="your draft seat (1-based); 0 = from draft_state.yaml"),
                games: int = typer.Option(20, help="games per opponent per option"), agent: str = "pro",
                scenarios: int = typer.Option(6, help="most likely scenarios per finalist")):
    """Overnight: pre-draft comparison + 'what if core members get sniped' plans for every finalist (UI: Draft)."""
    import ctypes
    import json as _json
    import sys as _sys
    import time as _time

    from .optimise.draft_assistant import load_state
    from .optimise.draftsim import quality_model
    from .optimise.evaluate import Evaluator
    from .optimise.roster import AGENTS
    from .reports.report import save
    from .sim.client import SimClient
    from .teams.catalogue import latest_catalogue
    from .paths import ROOT
    from .teams.contingency import Env, contingency_markdown, run_contingency

    if _sys.platform == "win32":  # keep the PC awake while this process runs (released when it exits)
        ctypes.windll.kernel32.SetThreadExecutionState(0x80000000 | 0x00000001 | 0x00000002)  # +DISPLAY: Modern Standby ignores SYSTEM_REQUIRED
    t0 = _time.time()
    log = lambda m: con.print(f"[dim]{(_time.time() - t0) / 60:6.1f}m[/dim] {m}")  # noqa: E731
    rules, entries, lib = _load(tournament)
    seat0 = (seat - 1) if seat else load_state(rules, entries).my_seat
    cat = latest_catalogue()
    if not cat:
        raise typer.Exit("no team catalogue: run `cobbledraft teams` first")
    out = ROOT / "reports" / f"draft_contingency_seat{seat0 + 1}.json"
    log(f"seat {seat0 + 1}, {agent} AI, {games} games per opponent -> {out}")
    with SimClient() as sim:
        env = Env(rules, entries, quality_model(entries, lib), lib, Evaluator(rules, lib, sim), sim)
        data = run_contingency(env, cat, seat0, games, AGENTS[agent], out, log=log, max_scen=scenarios)
    md = save(f"draft_contingency_seat{seat0 + 1}", contingency_markdown(data, cat))
    log(f"[green]done[/green] in {(_time.time() - t0) / 3600:.1f} h -> {md}")


@app.command("log-audit")
def log_audit(tournament: str = TOURNAMENT, games: int = typer.Option(6, help="games per pairing"),
              opponents: int = typer.Option(3, help="opponents per catalogue team"), agent: str = "pro",
              scan_only: str = typer.Option("", help="scan an existing log folder instead of simulating"),
              extra: str = typer.Option("", help="extra team file(s), comma separated, Showdown pastes (added to every round)")):
    """Simulate battles with full logs (reports/battle_logs/<stamp>/), scan them for odd AI behaviour, write a report."""
    import datetime as _dt
    import time as _time
    from types import SimpleNamespace
    from .analysis.log_audit import collect, save_findings, scan, summary
    from .optimise.evaluate import Evaluator
    from .optimise.opponent import sets_to_pool
    from .optimise.roster import AGENTS
    from .paths import ROOT
    from .sim.client import SimClient
    from .teams.catalogue import latest_catalogue
    from .data.sets import import_paste

    import sys as _sys
    if _sys.platform == "win32" and not scan_only:  # keep the PC awake while simulating (released on exit)
        import ctypes
        ctypes.windll.kernel32.SetThreadExecutionState(0x80000000 | 0x00000001 | 0x00000002)  # +DISPLAY: Modern Standby ignores SYSTEM_REQUIRED
    t0 = _time.time()
    log = lambda m: con.print(f"[dim]{(_time.time() - t0) / 60:6.1f}m[/dim] {m}")  # noqa: E731
    rules, entries, lib = _load(tournament)
    if scan_only:
        out = Path(scan_only)
    else:
        by = {e.name: e for e in entries}
        cat = latest_catalogue() or {"teams": []}
        teams = [(t["name"], [by[n] for n in t["roster"] if n in by]) for t in sorted(cat["teams"], key=lambda x: x["rank"])]
        for f in [x for x in extra.split(",") if x.strip()]:
            roster, _, unknown = sets_to_pool(import_paste(Path(f).read_text(encoding="utf-8")), entries)
            teams.append((Path(f).stem, roster))
        n = len(teams)
        pairs = sorted({(i, (i + d) % n) for i in range(n) for d in range(1, opponents + 1)})
        sim = SimClient(cache=False)
        env = SimpleNamespace(rules=rules, lib=lib, sim=sim, ev=Evaluator(rules, lib, sim))
        out = ROOT / "reports" / "battle_logs" / _dt.datetime.now().strftime("%Y%m%d_%H%M")
        collect(env, teams, pairs, games, AGENTS[agent], out, log=log)
        sim.close() if hasattr(sim, "close") else None
    found = scan(out, lib.dex)
    n_games = sum(1 for _ in out.glob("g*.log"))
    save_findings(found, out / "findings.jsonl")
    (out / "audit.md").write_text(summary(found, n_games), encoding="utf-8")
    log(f"{len(found)} findings in {n_games} games -> {out / 'audit.md'}")


def _keep_awake():
    import sys as _sys
    if _sys.platform == "win32":  # keep the PC awake while this process runs (released when it exits)
        import ctypes
        ctypes.windll.kernel32.SetThreadExecutionState(0x80000000 | 0x00000001 | 0x00000002)  # +DISPLAY: Modern Standby ignores SYSTEM_REQUIRED


@app.command("verify-best")
def verify_best(tournament: str = TOURNAMENT, rank: int = typer.Option(1, help="which catalogue rank to verify"),
                per_slot: int = 3, field: int = 4, screen_games: int = 16, confirm: int = 5, confirm_games: int = 24):
    """Proof check: is the catalogue's #1 roster locally optimal? Tests every legal 1-swap variant (same dice)."""
    import datetime as _dt
    import time as _time
    from .data.sets import export_team
    from .optimise.draftsim import quality_model, simulate_draft
    from .optimise.draft_assistant import load_state
    from .optimise.evaluate import Evaluator
    from .optimise.roster import AGENTS
    from .paths import ROOT
    from .sim.client import SimClient
    from .teams.catalogue import latest_catalogue
    from .teams.verify import neighbours, paired_diff, score_rosters

    _keep_awake()
    t0 = _time.time()
    log = lambda m: con.print(f"[dim]{(_time.time() - t0) / 60:6.1f}m[/dim] {m}")  # noqa: E731
    rules, entries, lib = _load(tournament)
    dex = lib.dex
    by = {e.name: e for e in entries}
    quality = quality_model(entries, lib)
    cat = latest_catalogue()
    fin = sorted([t for t in cat["teams"] if t.get("finalist")], key=lambda t: t["rank"] or 99)
    best_t = next(t for t in fin if t["rank"] == rank)
    best = [by[n] for n in best_t["roster"]]
    seat0 = (best_t.get("seat") or load_state(rules, entries).my_seat + 1) - 1
    opps = [(t["name"], [by[n] for n in t["roster"]]) for t in fin if t is not best_t]
    drafted = [o for s, o in enumerate(simulate_draft(entries, rules, quality, seed=5151, taken={seat0: best})) if s != seat0][:field]
    opps += [(f"bot-drafted {i + 1}", o) for i, o in enumerate(drafted)]
    types_of = lambda e: set(dex.species[e.species_id]["types"])  # noqa: E731
    variants = [("original", best)] + neighbours(best, entries, rules, quality, per_slot=per_slot, types_of=types_of)
    log(f"verifying #{rank} {best_t['name']}: {len(variants) - 1} one-swap variants x {len(opps)} opponents")
    export = lambda r: export_team(lib.team([e.species_id for e in r]), dex)  # noqa: E731
    prog = lambda d, n: log(f"  {d}/{n} jobs") if d and d % max(1, n // 10) == 0 else None  # noqa: E731
    with SimClient() as sim:
        ev = Evaluator(rules, lib, sim)
        log(f"[bold]1. screen: all variants, fast AI, {screen_games} games per opponent")
        P1 = score_rosters(ev, export, variants, opps, screen_games, AGENTS["lite"], progress=prog)
        d1 = paired_diff(P1, 0, screen_games)
        order = sorted(range(1, len(variants)), key=lambda i: -d1[i][0])
        top = [0] + order[:confirm]
        log(f"[bold]2. confirm: original + best {confirm} variants, pro AI, {confirm_games} games per opponent")
        P2 = score_rosters(ev, export, [variants[i] for i in top], opps, confirm_games, AGENTS["pro"], seed=8100, progress=prog)
        d2 = paired_diff(P2, 0, confirm_games)
    lines = [f"# Verify #{rank}: {best_t['name']}", "", f"Roster: {', '.join(best_t['roster'])}", "",
             f"Opponents ({len(opps)}): " + ", ".join(n for n, _ in opps), "",
             f"## Pro AI confirmation ({confirm_games} games per opponent, same dice for every roster)", "",
             "| roster | mean win % | vs original | +-2 SE | verdict |", "|---|---:|---:|---:|---|"]
    better = []
    for k, i in enumerate(top):
        m, se = d2[k]
        verdict = "baseline" if k == 0 else ("BETTER" if m > 2 * se else ("worse" if m < -2 * se else "no clear difference"))
        if verdict == "BETTER":
            better.append(variants[i][0])
        lines.append(f"| {variants[i][0]} | {100 * P2[k].mean():.1f} | {100 * m:+.1f} | {200 * se:.1f} | {verdict} |")
    lines += ["", f"## Fast-AI screen ({screen_games} games per opponent)", "", "| variant | vs original | +-2 SE |", "|---|---:|---:|"]
    for i in [0] + order:
        lines.append(f"| {variants[i][0]} | {100 * d1[i][0]:+.1f} | {200 * d1[i][1]:.1f} |")
    verdict = (f"NOT locally optimal: {', '.join(better)} beat it clearly." if better else
               "Locally optimal: no one-Pokemon swap beats it clearly with the pro AI.")
    lines[1:1] = ["", f"**Verdict:** {verdict}"]
    out = ROOT / "reports" / f"{_dt.datetime.now():%Y%m%d_%H%M}_verify_best.md"
    out.write_text("\n".join(lines), encoding="utf-8")
    log(verdict)
    log(f"report: {out}")


@app.command("ai-strength")
def ai_strength_cmd(tournament: str = TOURNAMENT, teams: int = 8, games: int = 10):
    """Proof check: pro AI vs a much deeper search (oracle), every pairing both ways. ~50% = pro is near its ceiling."""
    import time as _time
    from .data.sets import export_team
    from .optimise.evaluate import Evaluator
    from .optimise.roster import AGENTS
    from .sim.client import SimClient
    from .teams.catalogue import latest_catalogue
    from .teams.verify import ORACLE, ai_strength

    _keep_awake()
    t0 = _time.time()
    log = lambda m: con.print(f"[dim]{(_time.time() - t0) / 60:6.1f}m[/dim] {m}")  # noqa: E731
    rules, entries, lib = _load(tournament)
    by = {e.name: e for e in entries}
    fin = sorted([t for t in latest_catalogue()["teams"] if t.get("finalist")], key=lambda t: t["rank"] or 99)[:teams]
    export = lambda r: export_team(lib.team([e.species_id for e in r]), lib.dex)  # noqa: E731
    with SimClient() as sim:
        ev = Evaluator(rules, lib, sim)
        pairs = []
        for i, t in enumerate(fin):
            u = fin[(i + 1) % len(fin)]
            a, b = ev.bring([by[n] for n in t["roster"]], [by[n] for n in u["roster"]])
            pairs.append((t["name"], export(a), u["name"], export(b)))
        log(f"pro vs oracle {ORACLE}: {len(pairs)} pairings x 2 sides x {games} games")
        p, ci, g, rows = ai_strength(sim, rules.engine.format_id, pairs, games, AGENTS["pro"],
                                     progress=lambda d, n: log(f"  {d}/{n} jobs"))
    for r in rows:
        con.print(f"  {r[0]} vs {r[1]} ({r[2]}): oracle {100 * r[3]:.0f}% of {r[4]}")
    log(f"oracle wins {100 * p:.1f}% of {g} games (95% CI {100 * ci[0]:.0f}-{100 * ci[1]:.0f}%)")


if __name__ == "__main__":
    app()
