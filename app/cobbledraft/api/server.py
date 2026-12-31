"""HTTP API for the web app (web/).  Run:  uvicorn cobbledraft.api.server:app --port 8000

All game logic stays in the cobbledraft package; this module only exposes it as JSON.
Long work (simulations, draft rollouts, opponent analysis) runs as background jobs:
POST returns {job}, GET /api/jobs/{id} returns progress lines and, when done, the result.
"""
from __future__ import annotations

import math
import threading
import time
import traceback
import uuid
from functools import lru_cache
from pathlib import Path

import numpy as np
import yaml
from fastapi import Body, FastAPI, HTTPException
from fastapi.middleware.gzip import GZipMiddleware
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles

from ..analysis.stats import best_of, wilson
from ..data.dex import get_dex, to_id
from ..data.legality import check_roster, check_team
from ..data.pool import PoolEntry, load_pool
from ..data.rules import load_rules
from ..data.sets import SetLibrary, export_team, import_paste
from ..paths import CACHE_DIR, ROOT, TOURNAMENTS_DIR

app = FastAPI(title="Cobblemon Draft Lab API")
app.add_middleware(GZipMiddleware, minimum_size=2000)
WEB_DIST = ROOT / "web" / "dist"


# ------------------------------------------------------------------ shared state
class Ctx:
    def __init__(self, tournament: str):
        self.tournament = tournament
        self.rules = load_rules(tournament)
        self.entries, self.unmapped = load_pool(self.rules)
        self.lib = SetLibrary(self.rules, self.entries)
        self.dex = get_dex()
        self.by_name = {e.name: e for e in self.entries}
        self.by_id = {e.species_id: e for e in self.entries}
        from ..optimise.draftsim import quality_model
        self.quality = quality_model(self.entries, self.lib)


_ctx: dict[str, Ctx] = {}
_sim_jobs = None      # SimClient for batch work (6 workers by default)
_sim_battle = None    # SimClient for interactive battles (1 worker: battles run in the bridge's main thread)
_sim_lock = threading.Lock()


def ctx(t: str | None = None) -> Ctx:
    t = t or default_tournament()
    if t not in _ctx:
        _ctx[t] = Ctx(t)
    return _ctx[t]


def default_tournament() -> str:
    names = sorted(p.name for p in TOURNAMENTS_DIR.iterdir() if (p / "rules.yaml").exists())
    return "season4" if "season4" in names else names[0]


def sim():
    global _sim_jobs
    with _sim_lock:
        if _sim_jobs is None or _sim_jobs.proc.poll() is not None:
            from ..sim.client import SimClient
            _sim_jobs = SimClient()
        return _sim_jobs


def battle_sim():
    global _sim_battle
    with _sim_lock:
        if _sim_battle is None or _sim_battle.proc.poll() is not None:
            from ..sim.client import SimClient
            _sim_battle = SimClient(workers=1, cache=False)
        return _sim_battle


def evaluator(c: Ctx):
    from ..optimise.evaluate import Evaluator
    return Evaluator(c.rules, c.lib, sim())


@app.on_event("shutdown")
def _shutdown():
    for s in (_sim_jobs, _sim_battle):
        if s is not None:
            s.close()


# ------------------------------------------------------------------ jobs
JOBS: dict[str, dict] = {}


def start_job(kind: str, fn) -> dict:
    jid = uuid.uuid4().hex[:10]
    job = {"id": jid, "kind": kind, "status": "running", "log": [], "result": None, "error": None,
           "started": time.time(), "progress": None}

    def log(msg: str):
        job["log"].append(str(msg))

    def progress(done: int, total: int):
        job["progress"] = [done, total]

    def run():
        try:
            job["result"] = fn(log, progress)
            job["status"] = "done"
        except Exception as e:  # noqa: BLE001
            job["status"] = "error"
            job["error"] = f"{e}"
            job["log"].append(traceback.format_exc()[-1500:])
    JOBS[jid] = job
    threading.Thread(target=run, daemon=True).start()
    return {"job": jid}


@app.get("/api/jobs/{jid}")
def job_status(jid: str, since: int = 0):
    j = JOBS.get(jid)
    if not j:
        raise HTTPException(404, "job not found")
    return {**{k: v for k, v in j.items() if k != "log"}, "log": j["log"][since:], "log_len": len(j["log"]),
            "elapsed": time.time() - j["started"]}


# ------------------------------------------------------------------ serialisation
def sprite(c: Ctx, sid: str) -> dict:
    s = c.dex.species.get(sid) or {}
    base = to_id(s.get("baseSpecies", sid))
    forme = to_id(s.get("forme") or "")
    return {"full": f"{base}-{forme}" if forme else base, "base": base}


def entry_json(c: Ctx, e: PoolEntry) -> dict:
    s = c.dex.species[e.species_id]
    return {"name": e.name, "sid": e.species_id, "points": e.points, "types": s["types"], "stats": s["baseStats"],
            "bst": sum(s["baseStats"].values()), "mega": e.is_mega, "line": e.line, "sprite": sprite(c, e.species_id),
            "usage": round(100 * c.lib.viability(e.species_id), 2), "quality": round(c.quality[e.species_id], 3)}


def move_json(c: Ctx, m: str) -> dict | None:
    mv = c.dex.moves.get(to_id(m))
    if not mv:
        return None
    return {"id": to_id(m), "name": mv["name"], "type": mv["type"], "category": mv["category"], "bp": mv["basePower"],
            "accuracy": mv["accuracy"], "priority": mv.get("priority", 0), "desc": mv.get("shortDesc") or "",
            "target": mv.get("target")}


def set_json(c: Ctx, e: PoolEntry, s) -> dict:
    from ..teams import profile as P
    sp = c.dex.species[e.species_id]
    ab_id = P.ability_of(c.dex, e, s)
    ab = c.dex.abilities.get(ab_id, {})
    item = c.dex.items.get(to_id(s.item), {})
    return {**entry_json(c, e), "item": item.get("name", s.item), "itemDesc": item.get("shortDesc", ""),
            "ability": ab.get("name", ab_id), "abilityDesc": ab.get("shortDesc", ""), "nature": s.nature,
            "evs": {k: v for k, v in s.evs.items() if v}, "moves": [x for x in (move_json(c, m) for m in s.moves) if x],
            "roles": P.roles_of(c.dex, e, s), "speed": P.speed_of(c.dex, e, s), "types": sp["types"]}


def names_to_entries(c: Ctx, names: list[str]) -> list[PoolEntry]:
    out = []
    for n in names:
        e = c.by_name.get(n) or c.by_id.get(to_id(n))
        if e is None:
            raise HTTPException(400, f"'{n}' is not in the draft pool")
        out.append(e)
    return out


def team_sheet(c: Ctx, roster: list[PoolEntry]) -> list[dict]:
    sets = c.lib.team([e.species_id for e in roster])
    return [set_json(c, e, s) for e, s in zip(roster, sets)]


def comp_json(c: Ctx, comp) -> dict:
    return {"members": [e.name for e in comp.members], "leads": [e.name for e in comp.leads], "score": comp.score,
            "archetypes": comp.archetypes, "roles": comp.roles, "sim_win": comp.sim_win,
            "sim_ci": list(comp.sim_ci) if comp.sim_ci else None, "games": comp.sim_games, "per_opp": comp.per_opp}


def jsonable(x):
    if isinstance(x, dict):
        return {str(k): jsonable(v) for k, v in x.items()}
    if isinstance(x, (list, tuple)):
        return [jsonable(v) for v in x]
    if isinstance(x, (np.floating, float)):
        return None if not math.isfinite(float(x)) else float(x)
    if isinstance(x, np.integer):
        return int(x)
    if isinstance(x, np.ndarray):
        return jsonable(x.tolist())
    return x


# ------------------------------------------------------------------ meta, pool, rules
@app.get("/api/meta")
def meta(t: str | None = None):
    c = ctx(t)
    r = c.rules
    return {"tournament": c.tournament, "tournaments": sorted(p.name for p in TOURNAMENTS_DIR.iterdir() if (p / "rules.yaml").exists()),
            "name": r.name, "budget": r.draft.budget, "rosterMin": r.draft.roster_min, "rosterMax": r.draft.roster_max,
            "players": r.draft.players, "bring": r.battle.bring, "pick": r.battle.pick, "bestOf": r.battle.best_of,
            "level": r.battle.level, "gameType": r.battle.game_type, "maxMega": r.gimmicks.max_mega_per_battle,
            "pool": len(c.entries), "unmapped": c.unmapped, "format": r.engine.format_id}


@app.get("/api/pool")
def pool(t: str | None = None):
    c = ctx(t)
    return [entry_json(c, e) for e in sorted(c.entries, key=lambda e: (-e.points, -c.lib.viability(e.species_id)))]


@app.get("/api/rules")
def rules_text(t: str | None = None):
    c = ctx(t)
    return {"yaml": (c.rules.folder / "rules.yaml").read_text(encoding="utf-8"), "format": c.rules.engine.format_id}


# ------------------------------------------------------------------ catalogue + team plan
@app.get("/api/catalogue")
def catalogue(t: str | None = None):
    from ..teams.catalogue import latest_catalogue
    c = ctx(t)
    cat = latest_catalogue()
    if not cat:
        return {"teams": [], "missing": True}
    teams = [x for x in cat["teams"] if all(n in c.by_name for n in x["roster"])]
    for x in teams:
        x["members"] = [entry_json(c, c.by_name[n]) for n in x["roster"]]
    return {**cat, "teams": sorted(teams, key=lambda x: x["rank"])}


def _team(c: Ctx, tid: str) -> dict:
    from ..teams.catalogue import latest_catalogue
    cat = latest_catalogue() or {"teams": []}
    t = next((x for x in cat["teams"] if x["id"] == tid), None)
    if not t:
        raise HTTPException(404, "team not in the catalogue")
    return t


@lru_cache(maxsize=64)
def _threats_cached(t: str, names: tuple):
    from ..teams import profile as P
    c = ctx(t)
    return P.threats(evaluator(c), names_to_entries(c, list(names)), c.entries, top=12)


def roster_profile(c: Ctx, roster: list[PoolEntry], core: list[PoolEntry], leads: list[PoolEntry]) -> dict:
    from ..strategies.library import detect
    from ..teams import profile as P
    base = [c.lib.info(e.species_id).base for e in roster]
    chart = P.type_chart(c.dex, roster, base)
    th = _threats_cached(c.tournament, tuple(e.name for e in roster))
    arch_core = detect([c.lib.info(e.species_id).base for e in core]) if core else []
    return {
        "sheet": team_sheet(c, roster),
        "paste": export_team(c.lib.team([e.species_id for e in roster]), c.dex),
        "typeChart": [{"type": r.type, "mult": r.mult, "weak": r.weak, "resist": r.resist, "immune": r.immune} for r in chart],
        "coverageGaps": P.coverage_gaps(c.dex, base),
        "threats": [{"entry": entry_json(c, x.entry), "score": x.score, "speed": x.speed, "outspeeds": x.outspeeds,
                     "hits": [{"name": n, "frac": f, "move": mv} for n, f, mv in x.hits],
                     "answer": {"name": x.answer[0], "frac": x.answer[1], "move": x.answer[2]}} for x in th],
        "watchOuts": P.watch_outs(c.dex, c.lib, c.rules, roster, base, detect(base), chart, th, c.entries),
        "turnOne": P.turn_one(c.dex, c.lib, leads, [e for e in core if e not in leads]) if leads else [],
        "plans": [{"name": a["name"], "plan": a["plan"], "payoff": a["payoff"], "counters": a["counters"],
                   "members": [c.dex.species[m]["name"] if m in c.dex.species else m for m in a["members"]]} for a in arch_core],
        "archetypes": [a["name"] for a in detect(base)],
    }


@app.get("/api/team/{tid}")
def team_plan(tid: str, t: str | None = None):
    c = ctx(t)
    tm = _team(c, tid)
    roster = names_to_entries(c, tm["roster"])
    core = names_to_entries(c, tm["core"])
    leads = names_to_entries(c, tm["leads"])
    from ..teams.catalogue import latest_catalogue
    names = {x["id"]: x["name"] for x in (latest_catalogue() or {"teams": []})["teams"]}
    return jsonable({**tm, "members": [entry_json(c, e) for e in roster], **roster_profile(c, roster, core, leads),
                     "vsNamed": [{"id": k, "name": names.get(k, k), "win": v, "bo": best_of(v, c.rules.battle.best_of)}
                                 for k, v in sorted((tm.get("vs") or {}).items(), key=lambda kv: -kv[1])]})


@app.post("/api/roster/profile")
def roster_profile_api(body: dict = Body(...), t: str | None = None):
    c = ctx(t)
    roster = names_to_entries(c, body.get("names", []))
    return jsonable(roster_profile(c, roster, [], []))


@app.post("/api/draft-plan")
def draft_plan_api(body: dict = Body(...), t: str | None = None):
    from ..optimise.draft_assistant import load_state
    from ..teams import profile as P
    c = ctx(t)
    roster = names_to_entries(c, body["names"])
    seat0 = int(body.get("seat", 1)) - 1
    core = set(body.get("core") or [])
    taken = None
    if body.get("useState"):
        st = load_state(c.rules, c.entries)
        taken = {k: v for k, v in st.picks.items() if k != seat0 and v}
    imp = {e.species_id: 0.6 * (e.name in core) + 0.4 * c.quality[e.species_id] for e in roster}
    plan, _ = P.draft_plan(c.rules, c.entries, c.quality, roster, imp, seat0, sims=int(body.get("sims", 200)),
                           taken=taken, dex=c.dex, lib=c.lib)
    exp, p_all = P.draftability(plan)
    return {"expected": exp, "all": p_all, "size": len(roster),
            "plan": [{"round": s.round, "pick": s.pick_no, "entry": entry_json(c, s.entry), "available": s.available,
                      "goneNext": s.gone_next, "backups": [entry_json(c, b) for b in s.backups]} for s in plan]}


# ------------------------------------------------------------------ roster builder
@app.get("/api/my-roster")
def my_roster(t: str | None = None):
    c = ctx(t)
    f = c.rules.folder / "my_roster.yaml"
    names = [n for n in (yaml.safe_load(f.read_text(encoding="utf-8")) or [])] if f.exists() else []
    return {"names": [n for n in names if n in c.by_name]}


@app.put("/api/my-roster")
def save_my_roster(body: dict = Body(...), t: str | None = None):
    c = ctx(t)
    names = [e.name for e in names_to_entries(c, body.get("names", []))]
    (c.rules.folder / "my_roster.yaml").write_text(yaml.safe_dump(names, allow_unicode=True), encoding="utf-8")
    return {"ok": True}


@app.post("/api/roster/check")
def roster_check(body: dict = Body(...), t: str | None = None):
    c = ctx(t)
    roster = names_to_entries(c, body.get("names", []))
    return {"points": sum(e.points for e in roster), "size": len(roster), "problems": check_roster(roster, c.rules),
            "sheet": team_sheet(c, roster) if roster else []}


@app.get("/api/saved-rosters")
def saved_rosters(t: str | None = None):
    from ..reports.library import strong_rosters
    c = ctx(t)
    return [{"name": r.name, "names": r.names, "elo": r.elo, "note": r.note} for r in strong_rosters()
            if all(n in c.by_name for n in r.names)]


def _field(c: Ctx, exclude: list[str], n: int) -> list[tuple[str, list[PoolEntry]]]:
    from ..optimise.league import meta_rosters
    from ..teams.catalogue import latest_catalogue
    cat = latest_catalogue()
    rosters = []
    if cat:
        rosters = [(x["name"], x["roster"]) for x in sorted(cat["teams"], key=lambda x: x["rank"]) if x.get("finalist")]
    rosters += [(f"Ladder meta {i}", [e.name for e in r]) for i, r in enumerate(meta_rosters(c.entries, c.rules, c.quality), 1)]
    out, seen = [], [set(exclude)]
    for name, r in rosters:
        if all(x in c.by_name for x in r) and all(set(r) != s for s in seen):
            seen.append(set(r))
            out.append((name, names_to_entries(c, r)))
    return out[:n]


@app.post("/api/roster/compositions")
def roster_compositions(body: dict = Body(...), t: str | None = None):
    from ..optimise.compositions import compositions
    c = ctx(t)
    roster = names_to_entries(c, body["names"])
    fld = _field(c, body["names"], int(body.get("field", 5)))
    comps = compositions(evaluator(c), roster, fld, size=int(body.get("size", c.rules.battle.pick)), top=int(body.get("top", 6)))
    return jsonable({"comps": [comp_json(c, x) for x in comps], "field": [{"name": n, "roster": [e.name for e in r]} for n, r in fld]})


@app.post("/api/roster/simulate-compositions")
def roster_sim_comps(body: dict = Body(...), t: str | None = None):
    from ..optimise.compositions import Composition, simulate
    c = ctx(t)
    roster = names_to_entries(c, body["names"])
    fld = _field(c, body["names"], int(body.get("field", 5)))
    comps = [Composition(names_to_entries(c, x["members"]), x["score"], names_to_entries(c, x["leads"]), x.get("archetypes") or [],
                         x.get("roles") or []) for x in body["comps"]]
    games = int(body.get("games", 20))

    def run(log, progress):
        ev = evaluator(c)
        for i, comp in enumerate(comps):
            simulate(ev, roster, comp, fld, games=games)
            progress(i + 1, len(comps))
            log(f"{' + '.join(e.name for e in comp.members)}: {100 * (comp.sim_win or 0):.0f}%")
        return jsonable({"comps": [comp_json(c, x) for x in sorted(comps, key=lambda x: -(x.sim_win or 0))]})
    return start_job("compositions", run)


# ------------------------------------------------------------------ draft assistant
@app.get("/api/draft/state")
def draft_state(t: str | None = None):
    c = ctx(t)
    path = c.rules.folder / "draft_state.yaml"
    data = (yaml.safe_load(path.read_text(encoding="utf-8")) if path.exists() else {}) or {}
    picks = {int(k): [n for n in (v or []) if n in c.by_name] for k, v in (data.get("picks") or {}).items()}
    return {"mySeat": int(data.get("my_seat", 1)), "players": data.get("players") or [],
            "picks": {i: picks.get(i, []) for i in range(1, c.rules.draft.players + 1)}}


@app.put("/api/draft/state")
def save_draft_state(body: dict = Body(...), t: str | None = None):
    c = ctx(t)
    picks = {int(k): [e.name for e in names_to_entries(c, v)] for k, v in body.get("picks", {}).items()}
    data = {"my_seat": int(body.get("mySeat", 1)), "players": body.get("players") or [], "picks": picks}
    (c.rules.folder / "draft_state.yaml").write_text(
        "# Live draft state (edited from the app). Seats are 1-based in round-1 order.\n" + yaml.safe_dump(data, allow_unicode=True),
        encoding="utf-8")
    return {"ok": True}


@app.post("/api/draft/recommend")
def draft_recommend(body: dict = Body(...), t: str | None = None):
    from ..optimise.draft_assistant import DraftState, recommend
    from ..optimise.roster import RosterOptimiser
    c = ctx(t)
    seat = int(body["mySeat"])
    picks = {int(k) - 1: names_to_entries(c, v) for k, v in body["picks"].items()}
    for i in range(c.rules.draft.players):
        picks.setdefault(i, [])
    n_cand, ro = int(body.get("candidates", 12)), int(body.get("rollouts", 6))

    def run(log, progress):
        state = DraftState(my_seat=seat - 1, picks=picks)
        opt = RosterOptimiser(c.rules, c.entries, evaluator(c), log=lambda m: None)
        done = []
        recs = recommend(opt, state, n_candidates=n_cand, rollouts=ro,
                         log=lambda m: (done.append(m), log(m), progress(len(done), n_cand)))
        return {"recs": [{"entry": entry_json(c, r.entry), "mean": r.mean, "sd": r.sd,
                          "example": [x.name for x in r.example_roster]} for r in recs]}
    return start_job("draft", run)


@app.post("/api/draft/path")
def draft_path(body: dict = Body(...), t: str | None = None):
    """Live path for the chosen catalogue team + how every catalogue team looks from this board."""
    from ..teams import live_draft as L
    from ..teams.catalogue import latest_catalogue
    from ..teams.profile import alternatives
    c = ctx(t)
    seat0 = int(body.get("mySeat", 1)) - 1
    picks_names = {int(k) - 1: [n for n in v if n in c.by_name] for k, v in (body.get("picks") or {}).items()}
    for i in range(c.rules.draft.players):
        picks_names.setdefault(i, [])
    board = L.board_for(c.rules, c.entries, c.quality, picks_names, seat0, sims=int(body.get("sims", 250)))
    mine = names_to_entries(c, picks_names[seat0])
    teams = [x for x in (latest_catalogue() or {"teams": []})["teams"] if all(n in c.by_name for n in x["roster"])]
    chosen = next((x for x in teams if x["id"] == body.get("teamId")), None)
    # compare on one Elo scale: finalists by their final (pro AI) Elo; otherwise everyone by screening Elo
    finals = chosen is None or chosen.get("finalist")
    pool_t = [x for x in teams if x.get("finalist") or x is chosen] if finals else teams
    paths = {x["id"]: L.plan_team(c.rules, c.entries, c.quality, board, x, mine, c.by_name,
                                  strength=(x.get("elo") if finals else x.get("screen_elo"))) for x in pool_t}
    taken = set(board.taken_by)
    free = [e for e in c.entries if e.species_id not in taken]
    n = c.rules.draft.players

    def summary(p: L.TeamPath) -> dict:
        x = p.team
        return {"id": x["id"], "name": x["name"], "rank": x["rank"], "finalist": x.get("finalist", False), "style": x.get("style"),
                "elo": x.get("elo"), "strength": p.strength, "value": p.value, "expected": p.expected, "size": p.size,
                "coreAll": p.core_all, "owned": [e.name for e in p.owned], "lost": [e.name for e, _ in p.lost],
                "feasible": p.feasible, "note": p.note, "core": x.get("core", []),
                "members": [entry_json(c, c.by_name[m]) for m in x["roster"]]}

    def detail(p: L.TeamPath) -> dict:
        roster = names_to_entries(c, p.team["roster"]) + mine
        return {**summary(p),
                "steps": [{"entry": entry_json(c, s["entry"]), "pick": s["pick"], "round": s["round"], "available": s["available"],
                           "goneNext": s["goneNext"], "core": s["core"],
                           "backups": [entry_json(c, b) for b in alternatives(c.dex, c.lib, c.quality, s["entry"], roster, free)]}
                          for s in p.steps],
                "lostDetail": [{"entry": entry_json(c, e), "by": by + 1, "core": e.name in (p.team.get("core") or []),
                                "backups": [entry_json(c, b) for b in alternatives(c.dex, c.lib, c.quality, e, roster, free)]}
                               for e, by in p.lost],
                "dropped": [entry_json(c, e) for e in p.dropped],
                "ownedEntries": [entry_json(c, e) for e in p.owned]}

    cur = paths.get(body.get("teamId") or "")
    ranked = sorted(paths.values(), key=lambda p: -p.value)
    switch = [summary(p) for p in ranked if cur is not None and p is not cur and p.feasible
              and p.value > cur.value + L.SWITCH_MARGIN][:3]
    t0 = board.t0
    return jsonable({
        "board": {"pickNo": t0 + 1, "onClock": board.order[t0] + 1 if t0 < len(board.order) else None,
                  "myTurn": t0 < len(board.order) and board.order[t0] == seat0, "myNext": [s + 1 for s in board.my_slots[:4]],
                  "spent": sum(e.points for e in mine), "budget": c.rules.draft.budget, "mine": len(mine),
                  "rosterMax": c.rules.draft.roster_max, "players": n, "sims": int(board.gone.shape[0])},
        "path": detail(cur) if cur else None,
        "teams": [summary(p) for p in ranked],
        "switch": switch,
        "penalties": {"core": L.CORE_LOSS, "bench": L.BENCH_PENALTY, "margin": L.SWITCH_MARGIN},
        "scale": "final Elo (pro AI, finalists)" if finals else "screening Elo (all teams)",
    })


def _env(c: Ctx):
    from ..teams.contingency import Env
    return Env(c.rules, c.entries, c.quality, c.lib, evaluator(c), sim())


@app.post("/api/draft/verify")
def draft_verify(body: dict = Body(...), t: str | None = None):
    """Simulate the roster you would most likely end with for each team option, against one field."""
    from ..optimise.roster import AGENTS
    from ..teams.catalogue import latest_catalogue
    from ..teams.contingency import evaluate_options
    c = ctx(t)
    seat0 = int(body.get("mySeat", 1)) - 1
    picks_names = {int(k) - 1: [n for n in v if n in c.by_name] for k, v in (body.get("picks") or {}).items()}
    for i in range(c.rules.draft.players):
        picks_names.setdefault(i, [])
    games = int(body.get("games", 12))
    cat = latest_catalogue() or {"teams": []}
    by_id = {x["id"]: x for x in cat["teams"]}
    options = [by_id[i] for i in dict.fromkeys(body.get("teamIds") or []) if i in by_id][:5]
    tops = sorted([x for x in cat["teams"] if x.get("finalist")], key=lambda x: x["rank"])

    def run(log, progress):
        r = evaluate_options(_env(c), picks_names, seat0, options, tops, games, AGENTS["lite"], log=log, progress=progress)
        for o in r["options"]:
            o["roster"] = [entry_json(c, c.by_name[n]) for n in o["roster"]]
        return jsonable(r)
    return start_job("draft-verify", run)


@app.get("/api/draft/contingency")
def draft_contingency(seat: int = 0, t: str | None = None):
    """Precomputed contingency plans (cobbledraft contingency) for my seat, if any."""
    import json
    c = ctx(t)
    if not seat:
        path = c.rules.folder / "draft_state.yaml"
        seat = int(((yaml.safe_load(path.read_text(encoding="utf-8")) if path.exists() else {}) or {}).get("my_seat", 1))
    f = ROOT / "reports" / f"draft_contingency_seat{seat}.json"
    if not f.exists():
        return {"missing": True, "seat": seat}
    data = json.loads(f.read_text(encoding="utf-8"))
    for td in data.get("teams", {}).values():
        for sc in td["scenarios"]:
            for o in sc["options"]:
                o["roster"] = [entry_json(c, c.by_name[n]) for n in o["roster"] if n in c.by_name]
    if data.get("predraft"):
        for o in data["predraft"]["options"]:
            o["roster"] = [entry_json(c, c.by_name[n]) for n in o["roster"] if n in c.by_name]
    return jsonable(data)


# ------------------------------------------------------------------ opponent analysis
@app.post("/api/opponent/analyse")
def opponent_analyse(body: dict = Body(...), t: str | None = None):
    from ..optimise.opponent import analyse, analysis_json, report, sets_to_pool
    from ..reports.report import save
    c = ctx(t)
    my_sets, unknown = None, []
    if body.get("minePaste"):
        mine, my_sets, u = sets_to_pool(import_paste(body["minePaste"]), c.entries)
        unknown += u
    else:
        mine = names_to_entries(c, body["mine"])
    opp_sets = None
    if body.get("paste"):
        theirs, opp_sets, u = sets_to_pool(import_paste(body["paste"]), c.entries)
        unknown += u
    else:
        theirs = names_to_entries(c, body.get("theirs", []))
    name = body.get("name") or "opponent"
    games, deep = int(body.get("games", 30)), int(body.get("deep", 60))
    # team preview: both sides show 6, we choose which 4 (and the lead) - every 4-of-6 is a candidate
    preview = body.get("stage") == "preview"
    if preview and (len(mine) > c.rules.battle.bring or len(theirs) > c.rules.battle.bring):
        raise HTTPException(400, f"Team preview needs at most {c.rules.battle.bring} Pokémon per side.")
    if len(mine) < c.rules.battle.pick or len(theirs) < c.rules.battle.pick:
        raise HTTPException(400, f"Needs at least {c.rules.battle.pick} Pokémon per side (unknown: {unknown}).")
    opts = dict(k=c.rules.battle.pick, n_mine=6, n_theirs=4) if preview else {}

    def run(log, progress):
        if unknown:
            log(f"not in pool (ignored): {unknown}")
        a = analyse(evaluator(c), mine, theirs, opp_sets=opp_sets, my_sets=my_sets, games=games, deep_games=deep,
                    log=log, **opts)
        title = f"{'Team preview' if preview else 'Match plan'} vs {name}"
        md = report(a, mine, theirs, c.rules, c.lib, title, my_sets)
        path = save(f"{'preview' if preview else 'vs'}_{to_id(name)}", md)
        logs = a.deep[0].sim.logs[:1] if a.deep and a.deep[0].sim else []
        return {"markdown": md, "file": path.name, "theirs": [e.name for e in theirs], "sampleLog": logs[0] if logs else None,
                "summary": jsonable(analysis_json(a, c.rules))}
    return start_job("opponent", run)


# ------------------------------------------------------------------ batch simulator
AGENT_LEVELS = ["pro", "search", "lite", "greedy", "random"]


@app.post("/api/sim")
def batch_sim(body: dict = Body(...), t: str | None = None):
    from ..optimise.roster import AGENTS
    c = ctx(t)
    a, b = body["teamA"], body["teamB"]
    games = int(body.get("games", 100))
    spec_a, spec_b = AGENTS[body.get("agentA", "lite")], AGENTS[body.get("agentB", body.get("agentA", "lite"))]

    def run(log, progress):
        log(f"{games} games...")
        r = sim().run(c.rules.engine.format_id, a, b, games=games, agent_a=spec_a, agent_b=spec_b, keep_logs=1,
                      seed_base=int(time.time()) % 100000)
        lo, hi = wilson(r.wins_a + 0.5 * r.ties, r.games)
        return {"games": r.games, "winA": r.score_a, "ci": [lo, hi], "bo": best_of(r.score_a, c.rules.battle.best_of),
                "turns": r.avg_turns, "ties": r.ties, "errors": r.errors[:3], "log": r.logs[0] if r.logs else None}
    return start_job("sim", run)


@app.post("/api/paste/check")
def paste_check(body: dict = Body(...), t: str | None = None):
    c = ctx(t)
    sets = import_paste(body.get("text", "")) if body.get("text", "").strip() else []
    out = []
    for s in sets:
        sp = c.dex.species.get(s.species)
        sid = s.species
        out.append({"name": sp["name"] if sp else s.species, "sprite": sprite(c, sid) if sp else None,
                    "types": sp["types"] if sp else [], "item": s.item, "ability": s.ability,
                    "moves": [x for x in (move_json(c, m) for m in s.moves) if x]})
    # max > bring: a whole roster (opponent analysis), where battle-team rules (item clause, 1 mega) do not apply yet
    top = int(body.get("max") or c.rules.battle.bring)
    problems = check_team(sets, c.rules, c.dex) if sets and top <= c.rules.battle.bring else []
    n = len(sets)
    if sets and not c.rules.battle.pick <= n <= top:
        problems.insert(0, f"needs {c.rules.battle.pick}-{top} Pokémon (has {n})")
    return {"sets": out, "problems": problems, "ok": bool(sets) and n >= c.rules.battle.pick}


@app.post("/api/paste/from-names")
def paste_from_names(body: dict = Body(...), t: str | None = None):
    c = ctx(t)
    roster = names_to_entries(c, body.get("names", []))
    sets = c.lib.team([e.species_id for e in roster])
    return {"paste": export_team(sets, c.dex), "notes": c.lib.last_notes}


# ------------------------------------------------------------------ interactive battles
@app.post("/api/battle/start")
def battle_start(body: dict = Body(...), t: str | None = None):
    from ..optimise.roster import AGENTS
    c = ctx(t)
    level = body.get("level", "pro")
    v = battle_sim().battle_start(c.rules.engine.format_id, body["teamMe"], body["teamAi"], AGENTS[level],
                                  seed=int(body.get("seed") or (time.time() * 1000) % 1e9))
    return v


@app.post("/api/battle/{sid}/choose")
def battle_choose(sid: str, body: dict = Body(...)):
    return battle_sim().battle_choose(sid, body["choice"])


@app.post("/api/battle/{sid}/hint")
def battle_hint(sid: str):
    from ..optimise.roster import AGENTS
    return battle_sim().battle_hint(sid, AGENTS["pro"])


@app.delete("/api/battle/{sid}")
def battle_end(sid: str):
    try:
        return battle_sim().battle_end(sid)
    except RuntimeError:
        return {"ok": True}


# ------------------------------------------------------------------ strategies, reports, audit
@app.get("/api/strategies")
def strategies(t: str | None = None):
    from ..strategies.library import detect, load_library
    c = ctx(t)
    out = []
    for a in load_library():
        members = [e for e in c.entries if detect([c.lib.info(e.species_id).base], [a])]
        members.sort(key=lambda e: -c.lib.viability(e.species_id))
        out.append({"id": a["id"], "name": a["name"], "plan": a["plan"], "payoff": a["payoff"], "counters": a["counters"],
                    "members": [entry_json(c, e) for e in members[:24]], "count": len(members)})
    return out


@app.get("/api/reports")
def reports():
    files = sorted((ROOT / "reports").glob("*.md"), reverse=True)
    return [{"file": f.name, "title": f.stem[14:].replace("_", " ") or f.stem, "stamp": f.stem[:13]} for f in files]


@app.get("/api/reports/{name}")
def report_file(name: str):
    f = (ROOT / "reports" / name).resolve()
    if f.parent != (ROOT / "reports").resolve() or f.suffix != ".md" or not f.exists():
        raise HTTPException(404)
    return {"markdown": f.read_text(encoding="utf-8")}


@app.get("/api/audit")
def audit():
    files = sorted((ROOT / "reports").glob("*_ai_audit.json"), reverse=True)
    md = sorted((ROOT / "reports").glob("*_ai_audit.md"), reverse=True)
    import json
    data = json.loads(files[0].read_text(encoding="utf-8")) if files else None
    return {"data": data, "markdown": md[0].read_text(encoding="utf-8") if md else None}


# ------------------------------------------------------------------ sprite placeholders
# Showdown's HOME sprite folder serves a grey Poké Ball (HTTP 200, ~1.7 kB) for some forms it lacks,
# so the browser cannot detect them by load errors. Find them once (HEAD, tiny files) and cache to disk.
_SPRITE_FILE = CACHE_DIR / "sprite_placeholders.json"
_sprite_lock = threading.Lock()


def _scan_sprites(ids: list[str]) -> dict:
    import json
    import urllib.error
    import urllib.request
    from concurrent.futures import ThreadPoolExecutor
    with _sprite_lock:
        known = json.loads(_SPRITE_FILE.read_text(encoding="utf-8")) if _SPRITE_FILE.exists() else {}
        todo = [i for i in dict.fromkeys(ids) if i not in known]
        if not todo:
            return known

        def head(i: str):
            url = f"https://play.pokemonshowdown.com/sprites/home-centered/{i}.png"
            try:
                req = urllib.request.Request(url, method="HEAD", headers={"User-Agent": "cobbledraft-lab"})
                with urllib.request.urlopen(req, timeout=10) as r:
                    return i, int(r.headers.get("Content-Length") or 0) < 2500
            except urllib.error.HTTPError:
                return i, True
            except Exception:
                return i, None  # offline: try again next start
        with ThreadPoolExecutor(6) as ex:
            for i, bad in ex.map(head, todo):
                if bad is not None:
                    known[i] = bad
        _SPRITE_FILE.parent.mkdir(parents=True, exist_ok=True)
        _SPRITE_FILE.write_text(json.dumps(known, indent=0), encoding="utf-8")
        return known


@app.get("/api/sprites/missing")
def sprites_missing(t: str | None = None):
    c = ctx(t)
    ids = []
    for e in c.entries:
        ids.append(sprite(c, e.species_id)["full"])
        for f in (c.dex.species.get(e.species_id) or {}).get("otherFormes") or []:
            ids.append(sprite(c, to_id(f))["full"])
    known = _scan_sprites(ids)
    return sorted(k for k, bad in known.items() if bad)


# ------------------------------------------------------------------ static web app
if WEB_DIST.exists():
    app.mount("/assets", StaticFiles(directory=WEB_DIST / "assets"), name="assets")


@app.get("/{path:path}", include_in_schema=False)
def spa(path: str):
    if path.startswith("api/"):
        raise HTTPException(404)
    f = WEB_DIST / path
    if path and f.is_file():
        return FileResponse(f)
    index = WEB_DIST / "index.html"
    if index.exists():
        return FileResponse(index)
    return JSONResponse({"message": "web app not built: run `npm run build` in web/"}, status_code=404)
