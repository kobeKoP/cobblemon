"""Live draft guidance for a chosen target team, and "should I switch team?" during the draft.

One shared Monte Carlo of the rest of the draft (from the current board) is used for every team:
the other seats are draft bots (quality - price + noise, budget/clause aware); my seat makes no
picks in the simulation, because my picks are what we are planning. For every pool species we
record when another seat takes it; P(still there at my pick p) follows directly.

Team value from the current board (an explicit, documented estimate):
    value = strength - CORE_LOSS x E[(share of core missing)^1.5] - BENCH_PENALTY x E[missing bench members]
strength = final (pro AI) Elo when comparing finalists; screening Elo (one scale for all catalogue
teams) when the chosen team is not a finalist.
"""
from __future__ import annotations

import random
from dataclasses import dataclass, field

import numpy as np

from ..data.pool import PoolEntry
from ..data.rules import Rules
from ..optimise.draftsim import snake_order

# Calibrated on two measurements (an estimate, "verify" simulates the actual likely rosters):
#  - catalogue run: swapping 1-3 members for good backups changed Elo by -103..+195 (mean about 0)
#  - live test (2026-12-25): with all 4 core members taken, the likely roster of the #1 team won 38%
#    vs 58% for a reachable alternative (non-overlapping 95% CIs), roughly -250 Elo.
# So the cost grows with the share of the core that is gone:  CORE_LOSS x (missing share)^1.5
#  -> 1 of 4 missing about -30, 2 of 4 about -90, all 4 about -250.
CORE_LOSS = 250.0
BENCH_PENALTY = 5.0    # Elo per expected missing bench member
SWITCH_MARGIN = 25.0   # only suggest a switch when it is clearly better


@dataclass
class Board:
    order: list[int]          # seat (0-based) for every overall pick
    t0: int                   # index of the next pick to be made
    my_seat: int
    my_slots: list[int]       # my future pick indices (0-based overall)
    gone: np.ndarray          # [sims, n_pool] index at which another seat takes it (inf = never, -1 = already taken)
    taken_by: dict[str, int]  # species_id -> seat (0-based) for picks already on the board


@dataclass
class TeamPath:
    team: dict
    owned: list[PoolEntry]
    lost: list[tuple[PoolEntry, int]]                   # (entry, seat that took it / -1 = clause clash with my picks)
    dropped: list[PoolEntry]                            # no room left (budget / slots)
    steps: list[dict] = field(default_factory=list)     # planned picks: entry, pick, available, goneNext, core
    expected: float = 0.0
    size: int = 0
    core_all: float = 0.0
    value: float = 0.0
    strength: float = 0.0
    feasible: bool = True
    note: str = ""


def _arrays(pool: list[PoolEntry], quality: dict[str, float]):
    q = np.array([quality[e.species_id] for e in pool])
    pts = np.array([e.points for e in pool], dtype=float)
    lines = {l: i for i, l in enumerate(sorted({e.line for e in pool}))}
    line = np.array([lines[e.line] for e in pool])
    mega = np.array([e.is_mega for e in pool])
    return q, pts, line, mega


def simulate_board(rules: Rules, pool: list[PoolEntry], quality: dict[str, float], picks: dict[int, list[PoolEntry]],
                   my_seat: int, sims: int = 250, seed: int = 0) -> Board:
    n = rules.draft.players
    order = snake_order(n, rules.draft.roster_max, rules.draft.type)
    t0 = sum(len(v) for v in picks.values())
    taken_by = {e.species_id: s for s, v in picks.items() for e in v}
    mine_left = rules.draft.roster_max - len(picks.get(my_seat, []))
    my_slots = [t for t in range(t0, len(order)) if order[t] == my_seat][:mine_left]
    idx = {e.species_id: i for i, e in enumerate(pool)}
    q, pts, line, mega = _arrays(pool, quality)
    budget = rules.draft.budget
    gone = np.full((sims, len(pool)), np.inf)
    base_taken = np.zeros(len(pool), bool)
    for sid in taken_by:
        if sid in idx:
            base_taken[idx[sid]] = True
            gone[:, idx[sid]] = -1
    rng = random.Random(seed)
    nrng = np.random.default_rng(seed)
    for k in range(sims):
        lam = [rng.uniform(0.006, 0.018) for _ in range(n)]
        noise = [rng.uniform(0.03, 0.1) for _ in range(n)]
        max_megas = [rng.choice([1, 2, 2]) for _ in range(n)]
        target = [rng.randint(rules.draft.roster_min, rules.draft.roster_max) for _ in range(n)]
        avail = ~base_taken.copy()
        state = {s: {"lines": {line[idx[e.species_id]] for e in v if e.species_id in idx},
                     "spent": sum(e.points for e in v), "n": len(v), "megas": sum(e.is_mega for e in v)}
                 for s, v in ((s, picks.get(s, [])) for s in range(n))}
        for t in range(t0, len(order)):
            s = order[t]
            st = state[s]
            if s == my_seat or st["n"] >= target[s]:
                continue
            left = budget - st["spent"]
            slots_after = max(0, rules.draft.roster_min - st["n"] - 1)
            ok = avail & (pts <= left) & ~np.isin(line, list(st["lines"]))
            if st["megas"] >= max_megas[s]:
                ok &= ~mega
            if slots_after:
                cheap = np.sort(pts[avail])[:slots_after].sum()
                ok &= (left - pts) >= cheap
            if not ok.any():
                continue
            v = q - lam[s] * pts + nrng.normal(0, noise[s], len(pool))
            v[~ok] = -1e9
            j = int(np.argmax(v))
            avail[j] = False
            gone[k, j] = t
            st["n"] += 1
            st["spent"] += pts[j]
            st["lines"].add(line[j])
            st["megas"] += bool(mega[j])
    return Board(order, t0, my_seat, my_slots, gone, taken_by)


def plan_team(rules: Rules, pool: list[PoolEntry], quality: dict[str, float], board: Board, team: dict,
              mine: list[PoolEntry], by_name: dict[str, PoolEntry], strength: float | None = None) -> TeamPath:
    idx = {e.species_id: i for i, e in enumerate(pool)}
    roster = [by_name[n] for n in team["roster"] if n in by_name]
    core = set(team.get("core") or [])
    mine_ids = {e.species_id for e in mine}
    mine_lines = {e.line for e in mine}
    owned = [e for e in roster if e.species_id in mine_ids]
    lost, open_ = [], []
    for e in roster:
        if e.species_id in mine_ids:
            continue
        if e.species_id in board.taken_by:
            lost.append((e, board.taken_by[e.species_id]))
        elif e.line in mine_lines:
            lost.append((e, -1))
        else:
            open_.append(e)
    imp = {e.species_id: (1.0 if e.name in core else 0.0) * 0.6 + 0.4 * quality[e.species_id] for e in roster}
    # room: budget and roster slots after what I already drafted (my extras included)
    spent = sum(e.points for e in mine)
    open_.sort(key=lambda e: -imp[e.species_id])
    dropped = []
    while open_ and (spent + sum(e.points for e in open_) > rules.draft.budget
                     or len(mine) + len(open_) > rules.draft.roster_max
                     or len(open_) > len(board.my_slots)):
        dropped.append(open_.pop())  # least important first
    path = TeamPath(team, owned, lost, dropped, size=len(roster))
    if any(e.name in core for e in dropped):
        path.note = "a core member no longer fits your budget or slots"

    # greedy pick order on marginal availability (same rule as the pre-draft plan)
    def avail(e, slot_i):
        if slot_i >= len(board.my_slots):
            return 0.0
        return float(np.mean(board.gone[:, idx[e.species_id]] > board.my_slots[slot_i]))
    left = list(open_)
    planned = []  # (entry, slot index)
    for r in range(len(board.my_slots)):
        if not left:
            break
        e = max(left, key=lambda x: imp[x.species_id] * (avail(x, r) - avail(x, r + 1)) + 0.02 * imp[x.species_id] * avail(x, r) + 0.001 * avail(x, r))
        a, a2 = avail(e, r), avail(e, r + 1)
        path.steps.append({"entry": e, "pick": board.my_slots[r] + 1, "round": board.my_slots[r] // rules.draft.players + 1,
                           "available": a, "goneNext": (a - a2) / max(a, 1e-9), "core": e.name in core})
        planned.append((e, r))
        left.remove(e)

    # Monte Carlo outcome of following the plan
    sims = board.gone.shape[0]
    got = np.ones((sims, 0), bool)
    if planned:
        got = np.stack([board.gone[:, idx[e.species_id]] > board.my_slots[r] for e, r in planned], axis=1)
    is_core = np.array([e.name in core for e, _ in planned], bool)
    owned_core = sum(e.name in core for e in owned)
    n_core = len(core & {e.name for e in roster})
    core_got = owned_core + (got[:, is_core].sum(axis=1) if planned else np.zeros(sims))
    all_got = len(owned) + (got.sum(axis=1) if planned else np.zeros(sims))
    miss_core = n_core - core_got
    miss_bench = (len(roster) - n_core) - (all_got - core_got)
    path.expected = float(np.mean(all_got))
    path.core_all = float(np.mean(core_got >= n_core))
    path.strength = float(strength if strength is not None else (team.get("screen_elo") or 1500))
    share = np.clip(miss_core / max(1, n_core), 0, 1)
    path.value = float(path.strength - CORE_LOSS * np.mean(share ** 1.5) - BENCH_PENALTY * np.mean(miss_bench))
    if len(mine) + len(open_) < rules.draft.roster_min - 2 and not open_:
        path.feasible = False
    return path


def likely_roster(rules: Rules, path: TeamPath, mine: list[PoolEntry], free: list[PoolEntry],
                  quality: dict[str, float], backups) -> list[PoolEntry]:
    """The roster you most likely end with when chasing this team: your picks, the planned members
    that are probably still there (>= 50%), and the best free backup for every other member."""
    roster = list(mine)
    have = lambda: ({e.species_id for e in roster}, {e.line for e in roster})  # noqa: E731
    keep = [s["entry"] for s in path.steps if s["available"] >= 0.5]
    missing = [s["entry"] for s in path.steps if s["available"] < 0.5] + [e for e, _ in path.lost] + list(path.dropped)
    for e in keep:
        ids, lines = have()
        if e.line not in lines and sum(x.points for x in roster) + e.points <= rules.draft.budget:
            roster.append(e)
    for e in missing:
        ids, lines = have()
        for b in backups(e, roster + keep):
            if b.line not in lines and b.species_id not in ids and sum(x.points for x in roster) + b.points <= rules.draft.budget:
                roster.append(b)
                break
    # top up to the minimum roster size with the best affordable picks
    for e in sorted(free, key=lambda x: -quality[x.species_id]):
        if len(roster) >= rules.draft.roster_min:
            break
        ids, lines = have()
        if e.line not in lines and e.species_id not in ids and sum(x.points for x in roster) + e.points <= rules.draft.budget:
            roster.append(e)
    return roster[:rules.draft.roster_max]


_BOARDS: dict[tuple, Board] = {}


def board_for(rules: Rules, pool: list[PoolEntry], quality: dict[str, float], picks_names: dict[int, list[str]],
              my_seat: int, sims: int = 250) -> Board:
    """Cached per board state (picks + my seat)."""
    import json
    key = (id(rules), json.dumps({str(k): v for k, v in sorted(picks_names.items())}), my_seat, sims)
    if key not in _BOARDS:
        by = {e.name: e for e in pool}
        picks = {k: [by[n] for n in v if n in by] for k, v in picks_names.items()}
        if len(_BOARDS) > 32:
            _BOARDS.clear()
        _BOARDS[key] = simulate_board(rules, pool, quality, picks, my_seat, sims=sims)
    return _BOARDS[key]
