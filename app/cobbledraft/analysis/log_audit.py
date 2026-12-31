"""Battle-log audit: simulate many battles with full logs, store them, and scan them for odd AI behaviour.

collect()  -> reports/battle_logs/<stamp>/gNNNN.log (+ index.jsonl with teams, winner, agent errors)
scan()     -> findings per detector, with the log lines around each case, for a human to read

Detectors look at the Showdown protocol log only (plus the two team sheets), so they work for any AI.
Each one flags *suspicious* play; reading the examples decides what is a real bug.
"""
from __future__ import annotations

import json
import re
from collections import Counter, defaultdict
from dataclasses import asdict, dataclass, field
from pathlib import Path

from ..data.dex import Dex, to_id
from ..data.sets import import_paste

PROTECT = {"protect", "detect", "spikyshield", "kingsshield", "banefulbunker", "silktrap", "burningbulwark", "obstruct",
           "maxguard"}
REDIRECT = {"followme", "ragepowder", "spotlight", "allyswitch"}
ALLY_OK = {"pollenpuff", "beatup", "healpulse", "floralhealing", "lifedew", "helpinghand", "coaching", "acupressure",
           "aromaticmist", "decorate", "instruct", "skillswap", "entrainment", "doodle", "afteryou", "quash",
           "swagger", "flatter", "dragoncheer", "purify"}
VARIABLE_TYPE = {"weatherball", "terablast", "terrainpulse", "judgment", "multiattack", "naturalgift", "hiddenpower",
                 "revelationdance", "ivycudgel", "ragingbull", "aurawheel", "technoblast"}
ABSORB_TYPE = {"Water Absorb": "Water", "Storm Drain": "Water", "Dry Skin": "Water", "Volt Absorb": "Electric",
               "Lightning Rod": "Electric", "Motor Drive": "Electric", "Flash Fire": "Fire", "Well-Baked Body": "Fire",
               "Sap Sipper": "Grass", "Earth Eater": "Ground", "Levitate": "Ground"}
# attacks used for their side effect, not damage: a resisted one is not a mistake
UTILITY = {"fakeout", "icywind", "electroweb", "snarl", "bulldoze", "rocktomb", "uturn", "voltswitch", "flipturn",
           "partingshot", "knockoff", "nuzzle", "mortalspin", "rapidspin", "clearsmog", "lunge", "strugglebug",
           "mysticalfire", "spiritbreak", "breakingswipe", "trailblaze", "flamecharge", "scaleshot", "pollenpuff",
           "tarshot", "skittersmack", "pounce", "chillingwater", "infestation", "whirlpool", "firespin", "sandtomb"}
ABSORB = ("Water Absorb", "Volt Absorb", "Storm Drain", "Lightning Rod", "Flash Fire", "Sap Sipper", "Motor Drive",
          "Dry Skin", "Earth Eater", "Well-Baked Body", "Wind Rider", "Levitate", "Good as Gold", "Bulletproof",
          "Soundproof", "Dazzling", "Queenly Majesty", "Armor Tail", "Psychic Surge", "Telepathy", "Overcoat", "Oblivious")


@dataclass
class Finding:
    kind: str
    game: str
    turn: int
    side: str
    mon: str
    detail: str
    context: list[str] = field(default_factory=list)


# ------------------------------------------------------------------ collect
def collect(env, teams: list[tuple[str, list]], pairs: list[tuple[int, int]], games: int, agent, out_dir: Path,
            log=print, seed: int = 9000) -> Path:
    """teams: [(name, [PoolEntry...])]; pairs: (i, j) indices. Bring-6 chosen by the static screen."""
    from ..data.sets import export_team
    out_dir.mkdir(parents=True, exist_ok=True)
    ev = env.ev
    jobs, meta = [], []
    for k, (i, j) in enumerate(pairs):
        (na, ra), (nb, rb) = teams[i], teams[j]
        ba, bb = ev.bring(ra, rb) if len(ra) > 6 or len(rb) > 6 else (ra, rb)
        ta = export_team(env.lib.team([e.species_id for e in ba]), env.lib.dex)
        tb = export_team(env.lib.team([e.species_id for e in bb]), env.lib.dex)
        jobs.append({"fmt": env.rules.engine.format_id, "team_a": ta, "team_b": tb, "games": games,
                     "agent_a": agent, "agent_b": agent, "seed_base": seed + 1000 * k, "keep_logs": games})
        meta.append((na, nb, ta, tb))
    log(f"{len(jobs)} pairings x {games} games")
    results = env.sim.run_many(jobs, progress=lambda d, n: log(f"  {d}/{n} pairings done") if d % 10 == 0 or d == n else None)
    n = 0
    with (out_dir / "index.jsonl").open("w", encoding="utf-8") as idx:
        for (na, nb, ta, tb), r in zip(meta, results):
            for g, text in enumerate(r.logs):
                n += 1
                name = f"g{n:04d}"
                res = r.results[g] if g < len(r.results) else {}
                (out_dir / f"{name}.log").write_text(text, encoding="utf-8")
                idx.write(json.dumps({"game": name, "a": na, "b": nb, "teamA": ta, "teamB": tb,
                                      "winner": res.get("winner"), "turns": res.get("turns"),
                                      "errors": res.get("errors", [])}) + "\n")
            if r.errors:
                log(f"  {na} vs {nb}: {len(r.errors)} errors, e.g. {r.errors[0][:160]}")
    log(f"saved {n} logs to {out_dir}")
    return out_dir


# ------------------------------------------------------------------ scan
class Game:
    """Light state tracker over a Showdown log."""

    def __init__(self, name: str, lines: list[str], sets: dict[str, dict]):
        self.name, self.lines, self.sets = name, lines, sets   # sets: nickname -> {item, moves, ability}


def _ident(s: str) -> tuple[str, str]:
    """'p1a: Politoed' -> ('p1a', 'Politoed')"""
    pos, _, name = s.partition(": ")
    return pos.strip(), name.strip()


def _public(lines: list[str]) -> list[str]:
    """Resolve |split|pN blocks (secret line with exact HP, then public line): keep the exact one."""
    res, i = [], 0
    while i < len(lines):
        if lines[i].startswith("|split|"):
            res.append(lines[i + 1] if i + 1 < len(lines) else "")
            i += 3
            continue
        res.append(lines[i])
        i += 1
    return res


def scan(log_dir: Path, dex: Dex) -> list[Finding]:
    rows = [json.loads(l) for l in (log_dir / "index.jsonl").read_text(encoding="utf-8").splitlines() if l.strip()]
    found: list[Finding] = []
    for row in rows:
        lines = _public((log_dir / f"{row['game']}.log").read_text(encoding="utf-8").splitlines())
        found += scan_game(row, lines, dex)
    return found


def _sets_by_name(paste: str) -> dict[str, dict]:
    out = {}
    for block in paste.strip().split("\n\n"):
        head = block.strip().splitlines()[0]
        name = head.split(" @ ")[0].strip()
        name = re.sub(r"\s*\((M|F)\)$", "", name)
        item = head.split(" @ ")[1].strip() if " @ " in head else ""
        moves = [to_id(l[2:]) for l in block.splitlines() if l.startswith("- ")]
        abil = next((l.split(":", 1)[1].strip() for l in block.splitlines() if l.startswith("Ability:")), "")
        out[name] = {"item": to_id(item), "moves": moves, "ability": to_id(abil)}
    return out


def scan_game(row: dict, lines: list[str], dex: Dex) -> list[Finding]:
    g = row["game"]
    sets_a, sets_b = _sets_by_name(row["teamA"]), _sets_by_name(row["teamB"])
    # which team is p1? match the |poke|p1| species against team A
    p1_species = [l.split("|")[3].split(",")[0] for l in lines if l.startswith("|poke|p1|")]
    a_names = set(sets_a)
    p1_is_a = sum(any(s.startswith(n) or n.startswith(s.split("-")[0]) for n in a_names) for s in p1_species) >= len(p1_species) / 2
    side_sets = {"p1": sets_a if p1_is_a else sets_b, "p2": sets_b if p1_is_a else sets_a}

    out: list[Finding] = []
    turn = 0
    species: dict[str, str] = {}          # 'p1a' -> current species name
    active_name: dict[str, str] = {}      # 'p1a' -> nickname
    hp: dict[str, float] = {}             # nickname per side -> hp fraction
    last_protect_turn: dict[tuple, int] = {}
    protect_streak: dict[tuple, int] = defaultdict(int)
    switched_this_turn: set[str] = set()
    switch_count: dict[tuple, list[int]] = defaultdict(list)
    tr_active = False
    megas: set[str] = set()
    mega_holders: dict[str, set[str]] = {"p1": set(), "p2": set()}
    seen_active: dict[str, set[str]] = {"p1": set(), "p2": set()}
    last_move: dict | None = None
    fake_out_used: set[tuple] = set()
    boosts: dict[str, dict] = defaultdict(lambda: defaultdict(int))   # 'p1a' -> stat -> stage
    STAT_DROP_MOVES = {"dracometeor": "spa", "overheat": "spa", "leafstorm": "spa", "psychoboost": "spa", "fleurcannon": "spa",
                       "makeitrain": "spa", "closecombat": "def", "superpower": "atk", "hammerarm": "spe"}

    KEEP = ("|move|", "|-", "|switch|", "|drag|", "|faint|", "|turn|", "|cant|", "|detailschange|")

    def ctx(i: int, before: int = 14, after: int = 5) -> list[str]:
        return [l for l in lines[max(0, i - before): i + after] if l.startswith(KEEP)]

    def add(kind, i, side, mon, detail):
        out.append(Finding(kind, g, turn, side, mon, detail, ctx(i)))

    for side_id, sets in side_sets.items():
        for n, s in sets.items():
            if s["item"].endswith("ite") and s["item"] not in ("eviolite",) or s["item"] in ("redorb", "blueorb"):
                mega_holders[side_id].add(n)

    for i, ln in enumerate(lines):
        p = ln.split("|")
        if len(p) < 2:
            continue
        tag = p[1]
        if tag in ("-boost", "-unboost") and len(p) > 4 and p[4].isdigit():   # tracked here: absorb checks below also use -boost
            boosts[_ident(p[2])[0]][p[3]] += (1 if tag == "-boost" else -1) * int(p[4])
        if tag == "turn":
            turn = int(p[2])
            switched_this_turn.clear()
        elif tag in ("switch", "drag", "replace"):
            pos, name = _ident(p[2])
            active_name[pos] = name
            species[pos] = p[3].split(",")[0]
            switched_this_turn.add(pos)
            boosts.pop(pos, None)
            side = pos[:2]
            if tag == "switch" and turn > 0:
                switch_count[(side, name)].append(turn)
                t = switch_count[(side, name)]
                if len([x for x in t if x > turn - 6]) >= 3:
                    add("switch_loop", i, side, name, f"switched in {len(t)} times, 3+ within 6 turns")
        elif tag == "detailschange":
            pos, _ = _ident(p[2])
            species[pos] = p[3].split(",")[0]
        elif tag == "-clearallboost" or tag == "-clearboost":
            boosts.clear() if tag == "-clearallboost" else boosts.pop(_ident(p[2])[0], None)
        elif tag == "-prepare" and len(p) > 3 and to_id(p[3]) in ("solarbeam", "solarblade"):
            pos, name = _ident(p[2])
            if not any(x.startswith("|-anim|") for x in lines[i + 1:i + 3]):    # in sun it fires the same turn
                add("charge_without_sun", i, pos[:2], name, f"{p[3]} charging (no sun)")
        elif tag == "-damage" and last_move and "[from]" not in ln:
            tpos, tname = _ident(p[2])
            md = dex.moves.get(last_move["move"]) or {}
            if tpos[:2] == last_move["side"] and tpos != last_move["pos"] and md.get("target") == "allAdjacent":
                hpf = p[3].split(" ")[0]
                frac = 0.0 if hpf.startswith("0") else (int(hpf.split("/")[0]) / int(hpf.split("/")[1]) if "/" in hpf else 1.0)
                if frac < 0.5:
                    add("spread_hurts_partner", i, last_move["side"], last_move["name"], f"{md.get('name')} left partner {tname} at {frac:.0%}")
        elif tag == "-mega":
            megas.add(p[2][:2])
        elif tag == "move":
            pos, name = _ident(p[2])
            side = pos[:2]
            mv = to_id(p[3])
            tgt = p[4] if len(p) > 4 else ""
            still = "[still]" in ln or "[notarget]" in ln
            last_move = {"i": i, "pos": pos, "name": name, "move": mv, "target": tgt, "side": side}
            seen_active[side].add(name)        # it acted (so it had a chance to mega evolve)
            md = dex.moves.get(mv) or {}
            if mv == "struggle":
                add("struggle", i, side, name, "Struggle")
            stat = STAT_DROP_MOVES.get(mv)
            if stat and boosts[pos][stat] <= -4 and len([m for m in (side_sets[side].get(name) or {}).get("moves", []) if m != mv]) > 0:
                add("tanked_stat_spam", i, side, name, f"{p[3]} at {boosts[pos][stat]} {stat}")
            # Protect streaks
            if mv in PROTECT:
                key = (side, name)
                protect_streak[key] = protect_streak[key] + 1 if last_protect_turn.get(key) == turn - 1 else 1
                last_protect_turn[key] = turn
                if protect_streak[key] >= 3:
                    add("protect_streak", i, side, name, f"Protect-type move {protect_streak[key]} turns in a row")
                # alone on the field with no partner -> Protect only stalls unless something ticks
                ally = pos[:2] + ("b" if pos[2] == "a" else "a")
                if ally not in active_name and protect_streak[key] >= 2:
                    add("protect_alone", i, side, name, "consecutive Protect while alone")
            # redirection with no ally
            if mv in REDIRECT - {"allyswitch"}:
                ally = pos[:2] + ("b" if pos[2] == "a" else "a")
                if ally not in active_name:
                    add("redirect_alone", i, side, name, f"{p[3]} with no partner to protect")
            # friendly fire: single-target damaging move into own partner
            if tgt and tgt[:2] == side and tgt[:3] != pos and md.get("category") in ("Physical", "Special") and mv not in ALLY_OK:
                add("friendly_fire", i, side, name, f"{p[3]} into own partner {tgt}")
            # super-effective option ignored: chosen move resisted while the set has a 2x move on that target
            if tgt and tgt[:2] != side and md.get("category") in ("Physical", "Special") and mv not in VARIABLE_TYPE and not still:
                tpos = tgt.split(":")[0]
                tsp = dex.species.get(to_id(species.get(tpos, "")))
                me = side_sets[side].get(name) or side_sets[side].get(name.split("-")[0]) or {}
                if tsp and me and tpos not in switched_this_turn and not me.get("item", "").startswith("choice") and mv not in UTILITY and (md.get("priority") or 0) <= 0:
                    eff = dex.effectiveness(md["type"], tsp["types"])
                    alts = [(m, dex.effectiveness(dex.moves[m]["type"], tsp["types"]), dex.moves[m].get("basePower") or 0)
                            for m in me.get("moves", []) if m in dex.moves and m != mv and m not in VARIABLE_TYPE
                            and dex.moves[m].get("category") in ("Physical", "Special")]
                    best = max(alts, key=lambda a: a[1] * a[2], default=None)
                    if eff <= 0.5 and best and best[1] >= 2 and best[1] * best[2] > 2 * eff * (md.get("basePower") or 1):
                        add("resisted_choice", i, side, name, f"{p[3]} ({eff}x) on {species.get(tpos)} while {dex.moves[best[0]]['name']} is {best[1]}x")
            # Fake Out after the first turn on the field
            if mv == "fakeout":
                fake_out_used.add((side, name))
            # Trick Room cancelled by own side
            if mv == "trickroom" and tr_active:
                add("trickroom_cancel", i, side, name, "Trick Room used while Trick Room is up (ends it)")
        elif tag == "-fieldstart" and "Trick Room" in ln:
            tr_active = True
        elif tag == "-fieldend" and "Trick Room" in ln:
            tr_active = False
        elif tag == "-fail" and last_move:
            what = p[3] if len(p) > 3 else ""
            mv = last_move["move"]
            if mv in PROTECT:
                add("protect_fail", i, last_move["side"], last_move["name"], "Protect failed (used again, or moved last)")
            else:
                add("move_fail", i, last_move["side"], last_move["name"], f"{dex.moves.get(mv, {}).get('name', mv)} failed {what}".strip())
        elif tag == "-immune" and last_move:
            tpos, tname = _ident(p[2])
            if last_move["side"] != tpos[:2] and tpos not in switched_this_turn and "[from]" not in ln or (last_move["side"] != tpos[:2] and tpos not in switched_this_turn and "ability" in ln):
                md = dex.moves.get(last_move["move"]) or {}
                if md.get("target") in ("normal", "any", "adjacentFoe") or md.get("category") == "Status":
                    add("immune_target", i, last_move["side"], last_move["name"],
                        f"{md.get('name', last_move['move'])} into {tname} ({species.get(tpos)}) - immune{(' ' + p[3]) if len(p) > 3 else ''}")
        elif tag in ("-heal", "-boost", "-activate", "-immune") and "[from] ability:" in ln and last_move:
            ab = ln.split("[from] ability:")[1].split("|")[0].strip()
            tpos, tname = _ident(p[2])
            if ab in ABSORB_TYPE and last_move["side"] != tpos[:2] and tpos not in switched_this_turn and tag != "-immune":
                md = dex.moves.get(last_move["move"]) or {}
                if md.get("target") in ("normal", "any", "adjacentFoe") and md.get("type") == ABSORB_TYPE[ab]:
                    add("absorbed", i, last_move["side"], last_move["name"], f"{md.get('name')} absorbed by {tname}'s {ab}")
        elif tag == "-activate" and "ability: Lightning Rod" in ln or tag == "-activate" and "ability: Storm Drain" in ln:
            pass
        elif tag == "-damage" and "[from]" not in ln:
            pass

    # end-of-game checks
    winner = row.get("winner")
    if row.get("errors"):
        for e in row["errors"]:
            out.append(Finding("agent_error", g, 0, "", "", e[:300]))
    if (row.get("turns") or 0) >= 40 or winner == "tie":
        out.append(Finding("long_game", g, row.get("turns") or 0, "", "", f"{row.get('turns')} turns, winner {winner}"))
    for side in ("p1", "p2"):
        brought_megas = mega_holders[side] & seen_active[side]
        if brought_megas and side not in megas:
            out.append(Finding("mega_unused", g, turn, side, ",".join(sorted(brought_megas)), "mega holder made moves but never mega evolved"))
    return out


def summary(found: list[Finding], n_games: int, examples: int = 4) -> str:
    by = defaultdict(list)
    for f in found:
        by[f.kind].append(f)
    lines = [f"# Battle-log audit ({n_games} games)", "", "| Detector | Cases | Games | Per 100 games |", "|---|---:|---:|---:|"]
    for k, v in sorted(by.items(), key=lambda kv: -len(kv[1])):
        lines.append(f"| {k} | {len(v)} | {len({f.game for f in v})} | {100 * len(v) / max(1, n_games):.1f} |")
    for k, v in sorted(by.items(), key=lambda kv: -len(kv[1])):
        lines += ["", f"## {k}", ""]
        top = Counter(f.detail.split(" (")[0] if k in ("move_fail",) else f.detail for f in v).most_common(8)
        lines += [f"- {c}x {d}" for d, c in top]
        for f in v[:examples]:
            lines += ["", f"**{f.game} turn {f.turn} {f.side} {f.mon}**: {f.detail}", "```", *f.context, "```"]
    return "\n".join(lines)


def save_findings(found: list[Finding], path: Path):
    path.write_text("\n".join(json.dumps(asdict(f)) for f in found), encoding="utf-8")
