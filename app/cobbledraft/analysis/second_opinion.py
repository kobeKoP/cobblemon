"""Second opinion on the pro AI's decisions (runs sim-core/test/second_opinion.cjs in shards, then summarises).

usage: python -m cobbledraft.analysis.second_opinion <battle_logs dir> [games=60] [rate=0.25] [shards=6]
Writes <dir>/second_opinion.jsonl (one row per checked decision) and <dir>/second_opinion.md.
Regret = how much better the deep search's best option scores than the pro AI's pick, against the deep
search's equilibrium opponent mix (1 Pokemon at full HP = 2.5 points; small = noise, >2.5 = a real blunder).
"""
from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

from ..paths import ROOT

SCRIPT = ROOT / "sim-core" / "test" / "second_opinion.cjs"


def run(log_dir: Path, games: int = 60, rate: float = 0.25, shards: int = 6) -> Path:
    out = log_dir / "second_opinion.jsonl"
    out.unlink(missing_ok=True)
    flags = 0x00000040 if sys.platform == "win32" else 0   # IDLE_PRIORITY_CLASS: the PC stays usable
    procs = [subprocess.Popen(["node", str(SCRIPT), str(log_dir / "index.jsonl"), str(out), str(games), str(rate), str(k), str(shards)],
                              cwd=str(SCRIPT.parent.parent), creationflags=flags, stdout=subprocess.DEVNULL)
             for k in range(shards)]
    for p in procs:
        p.wait()
    return out


def summary(rows: list[dict]) -> str:
    n = len(rows)
    if not n:
        return "# Second opinion\n\nNo decisions checked."
    reg = sorted(r["regret"] for r in rows)
    pct = lambda f: 100 * sum(1 for r in rows if f(r)) / n  # noqa: E731
    lines = ["# Second opinion on the pro AI", "",
             f"{n} decisions re-checked by a much deeper search (oracle: 10x8 options, 4 samples, 2-turn rollouts, endgame playouts).", "",
             "| measure | value |", "|---|---:|",
             f"| oracle also plays the pro pick (in its mix) | {pct(lambda r: r['agree']):.0f}% |",
             f"| regret 0 (same value) | {pct(lambda r: r['regret'] <= 0.05):.0f}% |",
             f"| small regret (< 1 = under half a Pokemon) | {pct(lambda r: r['regret'] < 1):.0f}% |",
             f"| clear mistake (>= 1) | {pct(lambda r: r['regret'] >= 1):.1f}% |",
             f"| blunder (>= 2.5 = a Pokemon) | {pct(lambda r: r['regret'] >= 2.5):.1f}% |",
             f"| mean regret | {sum(reg) / n:.2f} |", f"| median regret | {reg[n // 2]:.2f} |", ""]
    by = {}
    for r in rows:
        k = "endgame (<= 3 left)" if sum(int(x) for x in r["alive"].split("v")) <= 3 else ("early (turn <= 2)" if r["turn"] <= 2 else "midgame")
        by.setdefault(k, []).append(r)
    lines += ["| phase | decisions | mean regret | mistakes >= 1 |", "|---|---:|---:|---:|"]
    for k, rs in sorted(by.items()):
        lines.append(f"| {k} | {len(rs)} | {sum(r['regret'] for r in rs) / len(rs):.2f} | {100 * sum(r['regret'] >= 1 for r in rs) / len(rs):.0f}% |")
    lines += ["", "## Biggest disagreements", ""]
    for r in sorted(rows, key=lambda r: -r["regret"])[:25]:
        lines += [f"- **regret {r['regret']:.2f}** game {r['game']} ({r['a']} vs {r['b']}, seed {r['seed']}) turn {r['turn']} {r['side']}: "
                  f"{r['me']} vs {r['foe']}", f"  - pro: `{r['pro']}` / oracle best: `{r['oracleBest']}` / oracle mix: {r['oracleMix']}"]
    return "\n".join(lines)


def main():
    d = Path(sys.argv[1])
    games = int(sys.argv[2]) if len(sys.argv) > 2 else 60
    rate = float(sys.argv[3]) if len(sys.argv) > 3 else 0.25
    shards = int(sys.argv[4]) if len(sys.argv) > 4 else 6
    if sys.platform == "win32":  # keep the PC awake while this runs
        import ctypes
        ctypes.windll.kernel32.SetThreadExecutionState(0x80000000 | 0x00000001 | 0x00000002)  # +DISPLAY: Modern Standby ignores SYSTEM_REQUIRED
    out = run(d, games, rate, shards)
    rows = [json.loads(x) for x in out.read_text(encoding="utf-8").splitlines() if x.strip()]
    (d / "second_opinion.md").write_text(summary(rows), encoding="utf-8")
    print(f"{len(rows)} decisions -> {d / 'second_opinion.md'}")


if __name__ == "__main__":
    main()
