"""Python client for sim-core (Node). Spawns the bridge once and sends batch jobs as JSON lines.

Results are cached in SQLite keyed on the full request, so re-running an analysis is free.
"""
from __future__ import annotations

import hashlib
import json
import sqlite3
import subprocess
import threading
from dataclasses import dataclass
from pathlib import Path

from ..paths import CACHE_DIR, SIM_CORE_DIR

# bump when sim-core behaviour changes, so cached results are not reused
SIM_VERSION = 12  # 12: endgame playout budget + turn cap 30; 11: AI-vs-AI choices simultaneous (p2 used to see p1's committed move); 10: endgame playouts only for the pro AI (made optimiser runs ~20x slower); 9: prune rule-useless actions, ability status immunity, support resampling; 8: status immunity in heuristic, Protect odds, endgame playouts, greedy fallback; 7: search AI tie-break + endgame samples; 6: multi-hit damage fix; 5: tactical candidates, rollouts, CRN, level enforcement, absorb/redirect abilities, mega-first, Fake Out first-action fix


@dataclass
class BatchResult:
    games: int
    wins_a: int
    wins_b: int
    ties: int
    avg_turns: float
    results: list[dict]
    logs: list[str]
    errors: list[str]

    @property
    def score_a(self) -> float:
        """Win rate of A counting ties as half."""
        return (self.wins_a + 0.5 * self.ties) / self.games if self.games else 0.0


class SimClient:
    def __init__(self, workers: int | None = None, cache: bool = True):
        env = None
        if workers:
            import os
            env = {**os.environ, "SIM_WORKERS": str(workers)}
        self.proc = subprocess.Popen(
            ["node", str(SIM_CORE_DIR / "src" / "bridge.cjs")],
            stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
            text=True, encoding="utf-8", bufsize=1, env=env,
        )
        # drain stderr continuously (a full pipe would block node); keep the last lines for error messages
        from collections import deque
        self._err = deque(maxlen=300)

        def _drain(stream, buf):
            for ln in stream:
                buf.append(ln)
        threading.Thread(target=_drain, args=(self.proc.stderr, self._err), daemon=True).start()
        self._lock = threading.Lock()
        self._next = 0
        self.cache = None
        if cache:
            CACHE_DIR.mkdir(parents=True, exist_ok=True)
            self.cache = sqlite3.connect(CACHE_DIR / "sims.sqlite", check_same_thread=False)
            self.cache.execute("CREATE TABLE IF NOT EXISTS sims (key TEXT PRIMARY KEY, value TEXT)")

    def _send(self, req: dict) -> dict:
        with self._lock:
            self._next += 1
            req = {**req, "id": self._next}
            assert self.proc.stdin and self.proc.stdout
            self.proc.stdin.write(json.dumps(req) + "\n")
            self.proc.stdin.flush()
            line = self.proc.stdout.readline()
        if not line:
            err = "".join(self._err)
            raise RuntimeError(f"sim-core exited: {err[-2000:]}")
        return json.loads(line)

    def matchups(self, team_a: str, team_b: str) -> dict:
        """Static damage matrix: off[i][j] = fraction of B_j's HP that A_i removes with its best move."""
        key = hashlib.sha256((f"mu{SIM_VERSION}" + team_a + "||" + team_b).encode()).hexdigest()
        if self.cache is not None:
            row = self.cache.execute("SELECT value FROM sims WHERE key=?", (key,)).fetchone()
            if row:
                return json.loads(row[0])
        out = self._send({"cmd": "matchups", "teamA": team_a, "teamB": team_b})
        if not out.get("ok"):
            raise RuntimeError(out.get("error"))
        if self.cache is not None:
            self.cache.execute("INSERT OR REPLACE INTO sims VALUES (?, ?)", (key, json.dumps(out)))
            self.cache.commit()
        return out

    # ---- interactive battles (human = p1 vs AI = p2), state lives in the bridge
    def _battle(self, cmd: str, **kw) -> dict:
        out = self._send({"cmd": cmd, **kw})
        if not out.get("ok", False) and cmd != "battle_choose":
            raise RuntimeError(out.get("error"))
        return out

    def battle_start(self, fmt: str, team_me: str, team_ai: str, agent, seed: int = 0) -> dict:
        return self._battle("battle_start", format=fmt, teamA=team_me, teamB=team_ai, agent=agent, seed=seed)

    def battle_choose(self, sid: str, choice: str) -> dict:
        return self._battle("battle_choose", sid=sid, choice=choice)

    def battle_hint(self, sid: str, agent) -> dict:
        return self._battle("battle_hint", sid=sid, agent=agent)

    def battle_end(self, sid: str) -> dict:
        return self._battle("battle_end", sid=sid)

    def ping(self) -> dict:
        return self._send({"cmd": "ping"})

    def run(self, fmt: str, team_a: str, team_b: str, games: int = 100, agent_a="greedy", agent_b="greedy",
            seed_base: int = 0, keep_logs: int = 0, summaries: bool = True) -> BatchResult:
        req = {"format": fmt, "teamA": team_a, "teamB": team_b, "agentA": agent_a, "agentB": agent_b,
               "games": games, "seedBase": seed_base, "keepLogs": keep_logs, "summaries": summaries, "v": SIM_VERSION}
        key = hashlib.sha256(json.dumps(req, sort_keys=True).encode()).hexdigest()
        if self.cache is not None:
            row = self.cache.execute("SELECT value FROM sims WHERE key=?", (key,)).fetchone()
            if row:
                return BatchResult(**json.loads(row[0]))
        out = self._send(req)
        if not out.get("ok"):
            raise RuntimeError(out.get("error") or out.get("errors"))
        res = BatchResult(games=out["games"], wins_a=out["wins"]["a"], wins_b=out["wins"]["b"], ties=out["wins"]["tie"],
                          avg_turns=out["avgTurns"], results=out.get("results") or [], logs=out.get("logs") or [],
                          errors=out.get("errors") or [])
        if self.cache is not None:
            self.cache.execute("INSERT OR REPLACE INTO sims VALUES (?, ?)", (key, json.dumps(res.__dict__)))
            self.cache.commit()
        return res

    def run_many(self, jobs: list[dict], progress=None) -> list[BatchResult]:
        """Run many batch jobs concurrently (the bridge interleaves them over its worker pool).
        jobs: dicts with keys fmt, team_a, team_b, games, agent_a, agent_b, seed_base, keep_logs."""
        out: list[BatchResult | None] = [None] * len(jobs)
        pending: dict[int, tuple[int, str]] = {}
        reqs = []
        for i, j in enumerate(jobs):
            req = {"format": j["fmt"], "teamA": j["team_a"], "teamB": j["team_b"], "agentA": j.get("agent_a", "greedy"),
                   "agentB": j.get("agent_b", "greedy"), "games": j.get("games", 100), "seedBase": j.get("seed_base", 0),
                   "keepLogs": j.get("keep_logs", 0), "summaries": True, "v": SIM_VERSION}
            key = hashlib.sha256(json.dumps(req, sort_keys=True).encode()).hexdigest()
            row = self.cache.execute("SELECT value FROM sims WHERE key=?", (key,)).fetchone() if self.cache is not None else None
            if row:
                out[i] = BatchResult(**json.loads(row[0]))
            else:
                reqs.append((i, key, req))
        done = len(jobs) - len(reqs)
        if progress:
            progress(done, len(jobs))
        with self._lock:
            assert self.proc.stdin and self.proc.stdout
            for i, key, req in reqs:
                self._next += 1
                pending[self._next] = (i, key)
                self.proc.stdin.write(json.dumps({**req, "id": self._next}) + "\n")
            self.proc.stdin.flush()
            while pending:
                line = self.proc.stdout.readline()
                if not line:
                    err = "".join(self._err)
                    raise RuntimeError(f"sim-core exited: {err[-2000:]}")
                msg = json.loads(line)
                i, key = pending.pop(msg["id"])
                if not msg.get("ok"):
                    raise RuntimeError(msg.get("error") or msg.get("errors"))
                res = BatchResult(games=msg["games"], wins_a=msg["wins"]["a"], wins_b=msg["wins"]["b"], ties=msg["wins"]["tie"],
                                  avg_turns=msg["avgTurns"], results=msg.get("results") or [], logs=msg.get("logs") or [],
                                  errors=msg.get("errors") or [])
                out[i] = res
                if self.cache is not None:
                    self.cache.execute("INSERT OR REPLACE INTO sims VALUES (?, ?)", (key, json.dumps(res.__dict__)))
                    self.cache.commit()
                done += 1
                if progress:
                    progress(done, len(jobs))
        return out  # type: ignore[return-value]

    def close(self):
        if self.proc.poll() is None:
            self.proc.stdin.close()
            try:
                self.proc.wait(timeout=10)
            except subprocess.TimeoutExpired:
                self.proc.kill()

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        self.close()
