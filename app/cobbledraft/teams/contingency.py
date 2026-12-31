"""Draft contingency plans, computed before the draft (overnight) and looked up live.

For every finalist team, from my seat:
  1. Run the shared draft simulation from an empty board and follow the team's pick plan.
  2. Group the simulated drafts by which core members get taken before I can pick them
     ("scenarios"); keep the most likely ones.
  3. For each scenario, rebuild a realistic board from one simulated draft in that scenario, at the
     moment the last loss becomes visible (my pick): other seats' picks so far, my picks so far
     (team members I got, a backup where a planned member was gone).
  4. Compare "stay" (the team, lost members replaced by the best free backups) with the best
     switch options from that board, by simulating the rosters I would most likely end up with
     against the same opponents (projected rosters of the other seats + top teams that are not options).
Before that, a pre-draft comparison of all finalists from the empty board.

The same option evaluation powers the live "Verify by simulation" button.
"""
from __future__ import annotations

import json
import time
from collections import Counter
from dataclasses import dataclass
from pathlib import Path

import numpy as np

from ..analysis.stats import best_of, wilson
from ..data.pool import PoolEntry
from ..data.rules import Rules
from ..data.sets import SetLibrary, export_team
from . import live_draft as L
from .profile import alternatives


@dataclass
class Env:
    rules: Rules
    pool: list[PoolEntry]
    quality: dict[str, float]
    lib: SetLibrary
    ev: object                # optimise.evaluate.Evaluator
    sim: object               # sim.client.SimClient

    @property
    def dex(self):
        return self.lib.dex

    @property
    def by_name(self) -> dict[str, PoolEntry]:
        return {e.name: e for e in self.pool}


def _entries(env: Env, names: list[str]) -> list[PoolEntry]:
    by = env.by_name
    return [by[n] for n in names if n in by]


def evaluate_options(env: Env, picks_names: dict[int, list[str]], my_seat: int, teams: list[dict], top_teams: list[dict],
                     games: int, agent, log=print, progress=None, seed: int = 31) -> dict:
    """Likely roster for each team option from this board, all simulated against one shared field."""
    from ..optimise.draftsim import simulate_draft
    rules, pool, quality = env.rules, env.pool, env.quality
    board = L.board_for(rules, pool, quality, picks_names, my_seat)
    mine = _entries(env, picks_names.get(my_seat, []))
    taken = set(board.taken_by)
    free = [e for e in pool if e.species_id not in taken]
    by = env.by_name
    options = []
    for x in teams:
        path = L.plan_team(rules, pool, quality, board, x, mine, by)
        r = L.likely_roster(rules, path, mine, free, quality,
                            lambda e, ro: alternatives(env.dex, env.lib, quality, e, ro, free, n=5))
        options.append((x, r))
        log(f"  {x['name']}: likely roster {', '.join(e.name for e in r)}")
    cur = {k: _entries(env, v) for k, v in picks_names.items()}
    drafted = simulate_draft(pool, rules, quality, seed=4242, taken=cur)
    proj = [(f"Seat {k + 1} (projected)", ro) for k, ro in enumerate(drafted) if k != my_seat and ro]
    names = {x["name"] for x, _ in options}
    tops = [(t["name"], _entries(env, t["roster"])) for t in top_teams if t["name"] not in names][:2]
    field = proj[:6 - len(tops)] + tops
    jobs, idx = [], []
    for oi, (x, r) in enumerate(options):
        for fn, fr in field:
            a, b = env.ev.bring(r, fr)
            jobs.append({"fmt": rules.engine.format_id, "games": games, "agent_a": agent, "agent_b": agent,
                         "team_a": export_team(env.lib.team([e.species_id for e in a]), env.dex),
                         "team_b": export_team(env.lib.team([e.species_id for e in b]), env.dex), "seed_base": seed + len(jobs)})
            idx.append(oi)
    log(f"  {len(jobs)} matchups x {games} games vs {len(field)} opponents")
    res = env.sim.run_many(jobs, progress=progress)
    out = []
    for oi, (x, r) in enumerate(options):
        rs = [q for q, k in zip(res, idx) if k == oi]
        w = sum(q.score_a * q.games for q in rs)
        g = sum(q.games for q in rs)
        out.append({"id": x["id"], "name": x["name"], "roster": [e.name for e in r],
                    "kept": [e.name for e in r if e.name in x["roster"]], "win": w / g if g else None,
                    "ci": list(wilson(w, g)) if g else None, "games": g,
                    "bo": float(np.mean([best_of(q.score_a, rules.battle.best_of) for q in rs])) if rs else None})
    out.sort(key=lambda o: -(o["win"] or 0))
    return {"options": out, "field": [n for n, _ in field]}


# ------------------------------------------------------------------ scenarios
def scenarios_for(env: Env, team: dict, my_seat: int, max_scen: int = 6, min_prob: float = 0.04) -> list[dict]:
    """Most likely 'core members lost' scenarios when following the team's plan from an empty board,
    each with a realistic board rebuilt from one simulated draft at the decision pick."""
    rules, pool, quality = env.rules, env.pool, env.quality
    empty = {i: [] for i in range(rules.draft.players)}
    board = L.board_for(rules, pool, quality, empty, my_seat)
    by = env.by_name
    path = L.plan_team(rules, pool, quality, board, team, [], by)
    idx = {e.species_id: i for i, e in enumerate(pool)}
    core = set(team.get("core") or [])
    planned = [(s["entry"], board.my_slots[i]) for i, s in enumerate(path.steps)]
    sims = board.gone.shape[0]
    keys = []
    for k in range(sims):
        lost = tuple(sorted(e.name for e, t in planned if e.name in core and board.gone[k, idx[e.species_id]] <= t))
        keys.append(lost)
    counts = Counter(keys)
    out = []
    for key, n in counts.most_common():
        p = n / sims
        if len(out) >= max_scen or (p < min_prob and out):
            break
        k = keys.index(key)  # representative simulated draft
        # decision time: my first pick after the last lost core member was taken by another seat
        # (you see the loss on the board then), or my first pick if nothing is lost
        gone_t = [board.gone[k, idx[e.species_id]] for e, _ in planned if e.name in key]
        last = max(gone_t) if gone_t else -1
        t_dec = next((t for t in board.my_slots if t > last), board.my_slots[-1])
        picks: dict[int, list[str]] = {i: [] for i in range(rules.draft.players)}
        mine: list[str] = []
        free_now = lambda: [e for e in pool if e.name not in {x for v in picks.values() for x in v} and e.name not in mine]  # noqa: E731
        planned_at = {t: e for e, t in planned}
        events = []  # (time, seat, name)
        for j, e in enumerate(pool):
            g = board.gone[k, j]
            if np.isfinite(g) and 0 <= g < t_dec:
                events.append((int(g), board.order[int(g)], e.name))
        for t in sorted(set([t for t in board.my_slots if t < t_dec])):
            events.append((t, my_seat, None))
        events.sort(key=lambda x: x[0])
        for t, s, name in events:
            if s != my_seat:
                if name not in mine:
                    picks[s].append(name)
                continue
            e = planned_at.get(t)
            taken_now = {x for v in picks.values() for x in v}
            if e is not None and e.name not in taken_now:
                mine.append(e.name)
            else:  # planned member already gone (or nothing planned): best backup that fits
                ro = _entries(env, mine) + _entries(env, team["roster"])
                base = e or max(free_now(), key=lambda x: quality[x.species_id])
                spent = sum(x.points for x in _entries(env, mine))
                lines = {x.line for x in _entries(env, mine)}
                for b in alternatives(env.dex, env.lib, quality, base, ro, free_now(), n=8):
                    if b.line not in lines and spent + b.points <= rules.draft.budget - 4:
                        mine.append(b.name)
                        break
        picks[my_seat] = mine
        out.append({"lost": list(key), "prob": p, "decisionPick": t_dec + 1,
                    "board": {str(s + 1): v for s, v in picks.items()}})
    return out


def run_contingency(env: Env, catalogue: dict, my_seat: int, games: int, agent, out_path: Path, log=print,
                    max_scen: int = 6, n_switch: int = 3) -> dict:
    teams = [t for t in catalogue["teams"] if t.get("finalist")]
    teams.sort(key=lambda t: t["rank"])
    by_id = {t["id"]: t for t in teams}
    data = json.loads(out_path.read_text(encoding="utf-8")) if out_path.exists() else {}
    if data.get("seat") != my_seat + 1 or data.get("catalogue") != catalogue.get("generated") or data.get("games") != games:
        data = {"seat": my_seat + 1, "catalogue": catalogue.get("generated"), "games": games, "agent": agent,
                "started": time.strftime("%Y-%m-%d %H:%M"), "predraft": None, "teams": {}}

    def save():
        data["updated"] = time.strftime("%Y-%m-%d %H:%M")
        out_path.write_text(json.dumps(data, indent=1), encoding="utf-8")

    t0 = time.time()
    done_games = [0]

    def prog(d, n):
        pass

    # plan the whole run first (for progress / ETA)
    plan = {t["id"]: scenarios_for(env, t, my_seat, max_scen=max_scen) for t in teams}
    total = len(teams) * 6 + sum(len(v) * (1 + n_switch) * 6 for v in plan.values())
    log(f"plan: pre-draft ({len(teams)} teams) + {sum(len(v) for v in plan.values())} scenarios -> about {total * games} games")

    def tick(n_matchups):
        done_games[0] += n_matchups * games
        el = time.time() - t0
        rate = done_games[0] / max(el, 1)
        left = max(0, total * games - done_games[0]) / max(rate, 1e-6)
        log(f"  progress {done_games[0]}/{total * games} games, {rate:.2f} games/s, about {left / 3600:.1f} h left")

    empty = {i: [] for i in range(env.rules.draft.players)}
    if not data.get("predraft"):
        log("[bold]pre-draft: every finalist from an empty board")
        r = evaluate_options(env, empty, my_seat, teams, [], games, agent, log=log, progress=prog)
        data["predraft"] = r
        save()
        tick(len(r["field"]) * len(teams))
    for t in teams:
        tdata = data["teams"].setdefault(t["id"], {"name": t["name"], "scenarios": []})
        done = {tuple(s["lost"]) for s in tdata["scenarios"]}
        for sc in plan[t["id"]]:
            if tuple(sc["lost"]) in done:
                continue
            label = "nothing lost" if not sc["lost"] else "lost " + ", ".join(sc["lost"])
            log(f"[bold]{t['name']}[/bold]: {label} ({sc['prob']:.0%} of drafts, decide at pick #{sc['decisionPick']})")
            picks = {int(k) - 1: v for k, v in sc["board"].items()}
            board = L.board_for(env.rules, env.pool, env.quality, picks, my_seat)
            mine = _entries(env, picks[my_seat])
            paths = [L.plan_team(env.rules, env.pool, env.quality, board, x, mine, env.by_name, strength=x.get("elo"))
                     for x in teams if x["id"] != t["id"]]
            alts = [p.team for p in sorted(paths, key=lambda p: -p.value)[:n_switch]]
            r = evaluate_options(env, picks, my_seat, [t] + alts, teams, games, agent, log=log, progress=prog)
            stay = next(o for o in r["options"] if o["id"] == t["id"])
            best = r["options"][0]
            # only call a switch when it is clearly better (95% intervals do not overlap)
            switch = best["id"] != t["id"] and best["ci"][0] > stay["ci"][1]
            tdata["scenarios"].append({**sc, "options": r["options"], "field": r["field"],
                                       "advice": best["id"] if switch else t["id"], "switch": switch})
            save()
            tick(len(r["field"]) * len(r["options"]))
            log(f"  -> {'SWITCH to ' + best['name'] if switch else 'stay'} (stay {stay['win']:.0%}, best {best['name']} {best['win']:.0%})")
    data["finished"] = time.strftime("%Y-%m-%d %H:%M")
    save()
    return data


def contingency_markdown(data: dict, catalogue: dict) -> str:
    names = {t["id"]: t["name"] for t in catalogue["teams"]}
    pct = lambda x: f"{100 * x:.0f}%"  # noqa: E731
    L_ = [f"# Draft contingency plans (seat {data['seat']})", "",
          f"AI: pro (both sides), {data['games']} games per opponent; opponents = projected rosters of the other seats "
          "from that board + top teams that are not options. A switch is only advised when its 95% interval is fully above staying.", ""]
    if data.get("predraft"):
        L_ += ["## Before the draft: which team to go for", "", "| Team | Win % | 95% CI | Bo5 |", "|---|---:|---|---:|"]
        for o in data["predraft"]["options"]:
            L_.append(f"| {o['name']} | {pct(o['win'])} | {pct(o['ci'][0])}-{pct(o['ci'][1])} | {pct(o['bo'])} |")
        L_.append("")
    for tid, td in data["teams"].items():
        L_ += [f"## {td['name']}", ""]
        for s in td["scenarios"]:
            what = "Nothing important lost" if not s["lost"] else "Lost: " + ", ".join(s["lost"])
            adv = f"**switch to {names.get(s['advice'], s['advice'])}**" if s["switch"] else "**stay**"
            L_.append(f"- {what} ({pct(s['prob'])} of drafts, decide at pick #{s['decisionPick']}): {adv}  ")
            L_.append("  " + "; ".join(f"{o['name']} {pct(o['win'])} ({pct(o['ci'][0])}-{pct(o['ci'][1])})" for o in s["options"]))
        L_.append("")
    return "\n".join(L_)
