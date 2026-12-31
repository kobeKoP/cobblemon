"""Set library: movesets / items / abilities / spreads per Pokémon.

Priority of sources:
  1. manual sets (config/tournaments/<t>/sets/*.txt, Showdown paste) - e.g. from the Claude hand-off
  2. usage statistics (Smogon chaos JSON listed in rules.yaml -> usage.sources)
  3. heuristic generator (STAB + coverage + Protect, flagged as 'generated')
Everything is filtered through the legality checker (learnsets, bans, combos).
"""
from __future__ import annotations

import hashlib
import json
import re
from dataclasses import dataclass, field, replace
from functools import cached_property
from pathlib import Path

from ..paths import CACHE_DIR, ROOT
from .dex import Dex, get_dex, to_id
from .legality import PokemonSet, check_set, clause_bans
from .pool import PoolEntry
from .rules import Rules

STATS = ["hp", "atk", "def", "spa", "spd", "spe"]
STAT_LABEL = {"hp": "HP", "atk": "Atk", "def": "Def", "spa": "SpA", "spd": "SpD", "spe": "Spe"}
AWKWARD_MOVES = {"futuresight", "doomdesire", "focuspunch", "lastresort", "dreameater", "synchronoise", "belch",
                 "steelroller", "solarbeam", "solarblade", "skyattack", "meteorbeam", "hyperbeam", "gigaimpact",
                 "selfdestruct", "explosion", "mistyexplosion", "finalgambit", "outrage", "thrash", "petaldance",
                 "uproar", "rollout", "iceball", "fling", "naturalgift", "trumpcard", "spitup", "dig", "dive", "fly",
                 "bounce", "phantomforce", "shadowforce", "geomancy", "razorwind", "skullbash", "freezeshock", "iceburn"}
PROTECT_MOVES = {"protect", "detect", "spikyshield", "kingsshield", "banefulbunker", "silktrap", "burningbulwark", "obstruct"}
# Generic fallback item preferences when usage data is missing
FALLBACK_ITEMS = ["sitrusberry", "lifeorb", "focussash", "assaultvest", "leftovers", "choicescarf", "choicespecs",
                  "choiceband", "expertbelt", "lumberry", "rockyhelmet", "safetygoggles", "covertcloak", "clearamulet",
                  "mysticwater", "charcoal", "miracleseed", "magnet", "nevermeltice", "blackbelt", "poisonbarb",
                  "softsand", "sharpbeak", "twistedspoon", "silverpowder", "hardstone", "spelltag", "dragonfang",
                  "blackglasses", "metalcoat", "silkscarf", "fairyfeather", "wiseglasses", "muscleband",
                  "shellbell", "widelens", "scopelens", "kingsrock", "mentalherb", "whiteherb", "powerherb",
                  "ejectbutton", "ejectpack", "redcard", "roomservice", "throatspray", "weaknesspolicy", "blunderpolicy",
                  "adrenalineorb", "aguavberry", "figyberry", "iapapaberry", "magoberry", "wikiberry", "chopleberry",
                  "occaberry", "passhoberry", "wacanberry", "rindoberry", "yacheberry", "shucaberry", "cobaberry",
                  "payapaberry", "tangaberry", "chartiberry", "kasibberry", "habanberry", "colburberry", "babiriberry",
                  "roseliberry", "chilanberry"]


@dataclass
class SetInfo:
    """A set plus the ranked alternatives the optimiser may swap in."""
    base: PokemonSet
    source: str                                     # manual | usage:<file> | generated
    usage: float = 0.0                              # usage share in primary source (viability signal)
    items: list[tuple[str, float]] = field(default_factory=list)   # ranked (item id, weight)
    moves: list[tuple[str, float]] = field(default_factory=list)   # ranked (move id, weight)
    abilities: list[tuple[str, float]] = field(default_factory=list)
    spreads: list[tuple[str, dict, float]] = field(default_factory=list)  # (nature, evs, weight)
    teammates: dict[str, float] = field(default_factory=dict)


def sp_to_evs(sp: list[int]) -> dict[str, int]:
    evs = {s: min(252, max(0, 8 * v - 4)) if v > 0 else 0 for s, v in zip(STATS, sp)}
    return clamp_evs(evs)


def clamp_evs(evs: dict[str, int], total: int = 510) -> dict[str, int]:
    """Trim the smallest investments until the spread fits the EV total (multiples of 4)."""
    evs = {k: v - v % 4 for k, v in evs.items()}
    while sum(evs.values()) > total:
        k = min((k for k in evs if evs[k] > 0), key=lambda k: evs[k])
        evs[k] = max(0, evs[k] - min(evs[k], sum(evs.values()) - total + (-(sum(evs.values()) - total)) % 4))
    return {k: v for k, v in evs.items() if v}


def parse_spread(key: str, fmt: str) -> tuple[str, dict]:
    nature, nums = key.split(":")
    vals = [int(x) for x in nums.split("/")]
    evs = sp_to_evs(vals) if fmt == "champions_sp" else dict(zip(STATS, vals))
    return nature, evs


def _ranked(d: dict) -> list[tuple[str, float]]:
    tot = sum(d.values()) or 1.0
    return [(k, v / tot) for k, v in sorted(d.items(), key=lambda kv: -kv[1]) if v > 0]


class SetLibrary:
    def __init__(self, rules: Rules, pool: list[PoolEntry], dex: Dex | None = None):
        self.rules = rules
        self.dex = dex or get_dex()
        self.pool = {e.species_id: e for e in pool}
        self.last_notes: list[dict] = []   # team-aware move swaps made by the last team() call

    # ---------- usage data (extracted once for the pool, then cached) ----------
    @cached_property
    def usage_data(self) -> dict[str, dict]:
        cfg = self.rules.usage
        udir = ROOT / cfg.dir
        sig = hashlib.sha1(json.dumps([cfg.dir, cfg.sources, sorted(self.pool)]).encode()).hexdigest()[:12]
        cache = CACHE_DIR / f"usage_{sig}.json"
        if cache.exists():
            return json.loads(cache.read_text(encoding="utf-8"))
        out: dict[str, dict] = {}
        for src in cfg.sources:
            path = udir / f"{src}.json"
            if not path.exists():
                continue
            raw = json.loads(path.read_text(encoding="utf-8"))["data"]
            for name, v in raw.items():
                sid = to_id(name)
                if sid in self.pool and sid not in out:
                    out[sid] = {"source": src, "usage": v.get("usage", 0.0),
                                **{k: v.get(k, {}) for k in ("Moves", "Items", "Abilities", "Spreads", "Teammates")}}
        CACHE_DIR.mkdir(parents=True, exist_ok=True)
        cache.write_text(json.dumps(out), encoding="utf-8")
        return out

    @cached_property
    def manual_sets(self) -> dict[str, PokemonSet]:
        folder = (self.rules.folder or Path(".")) / "sets"
        out: dict[str, PokemonSet] = {}
        if folder.exists():
            for f in sorted(folder.glob("*.txt")):
                for s in import_paste(f.read_text(encoding="utf-8"), self.dex):
                    key = s.species
                    # paste names the party form; map to pool's mega entry if the item is its stone
                    for sid, e in self.pool.items():
                        if e.party_id == s.species and (e.mega_stone or "") == to_id(s.item):
                            key = sid
                    out[key] = s
        return out

    def viability(self, sid: str) -> float:
        u = self.usage_data.get(sid)
        return float(u["usage"]) if u and u["source"] == self.rules.usage.sources[0] else 0.0

    # ---------- building ----------
    def info(self, sid: str) -> SetInfo:
        if sid in self._infos:
            return self._infos[sid]
        e = self.pool[sid]
        u = self.usage_data.get(sid)
        if sid in self.manual_sets:
            base = self.manual_sets[sid]
            info = SetInfo(base=base, source="manual", usage=self.viability(sid))
            if u:
                self._fill_from_usage(info, u, e)
        elif u:
            info = SetInfo(base=PokemonSet(species=sid), source=f"usage:{u['source']}", usage=self.viability(sid))
            self._fill_from_usage(info, u, e)
            info.base = self._assemble(e, info)
        else:
            info = self._generate(e)
        info.base = self._repair(e, info)
        self._infos[sid] = info
        return info

    def _repair(self, e: PoolEntry, info: SetInfo) -> PokemonSet:
        """Make a set legal under the rules (banned combos/moves): swap the offending move/ability."""
        base = info.base
        for combo in self.rules.banned_combos:
            if not any(combo.name in p for p in self.problems(base)):
                continue
            if combo.move and to_id(combo.move) in {to_id(m) for m in base.moves}:
                alt = [m for m, _ in info.moves if m not in {to_id(x) for x in base.moves}]
                base = replace(base, moves=[m for m in base.moves if to_id(m) != to_id(combo.move)] + alt[:1])
            elif combo.ability:
                alts = [a for a, _ in info.abilities if a != to_id(base.ability)] or \
                       [to_id(a) for a in self.dex.species[e.party_id]["abilities"].values() if to_id(a) != to_id(base.ability)]
                if alts:
                    base = replace(base, ability=alts[0])
        return base

    @cached_property
    def _infos(self) -> dict[str, SetInfo]:
        return {}

    def _legal_moves(self, e: PoolEntry) -> set[str]:
        _, banned, _ = clause_bans(self.rules)
        return (self.dex.learnset(e.species_id) | self.dex.learnset(e.party_id)) - banned

    def _fill_from_usage(self, info: SetInfo, u: dict, e: PoolEntry):
        legal = self._legal_moves(e)
        info.moves = [(m, w) for m, w in _ranked(u["Moves"]) if m in legal and m in self.dex.moves]
        banned_items, _, banned_abilities = clause_bans(self.rules)
        info.items = [(i, w) for i, w in _ranked(u["Items"]) if i in self.dex.items and i not in banned_items
                      and (not self.dex.items[i].get("megaStone") or i == e.mega_stone)]
        party_ab = {to_id(a) for a in self.dex.species[e.party_id]["abilities"].values()}
        info.abilities = [(a, w) for a, w in _ranked(u["Abilities"]) if a in party_ab and a not in banned_abilities] or \
                         [(to_id(a), 1.0) for a in self.dex.species[e.party_id]["abilities"].values()
                          if to_id(a) not in banned_abilities]
        fmt = self.rules.usage.spread_format if u["source"].startswith("gen9champions") else "evs"
        info.spreads = []
        for k, w in _ranked(u["Spreads"])[:8]:
            try:
                nat, evs = parse_spread(k, fmt)
                info.spreads.append((nat, evs, w))
            except ValueError:
                continue
        info.teammates = {to_id(k): v for k, v in u.get("Teammates", {}).items()}

    def _assemble(self, e: PoolEntry, info: SetInfo) -> PokemonSet:
        item = e.mega_stone or (info.items[0][0] if info.items else "sitrusberry")
        moves = [m for m, _ in info.moves[:4]]
        if item.startswith("choice"):
            moves = [m for m, _ in info.moves if m not in PROTECT_MOVES][:4]
        nature, evs = (info.spreads[0][0], info.spreads[0][1]) if info.spreads else self._default_spread(e)
        ability = info.abilities[0][0] if info.abilities else ""
        return PokemonSet(species=e.species_id, item=item, ability=ability, moves=moves, nature=nature, evs=evs)

    def _default_spread(self, e: PoolEntry) -> tuple[str, dict]:
        bs = self.dex.species[e.species_id]["baseStats"]
        phys = bs["atk"] >= bs["spa"]
        fast = bs["spe"] >= 80
        atk = "atk" if phys else "spa"
        evs = {atk: 252, ("spe" if fast else "hp"): 252, ("hp" if fast else "def"): 4}
        nature = ({True: "Jolly", False: "Timid"} if fast else {True: "Adamant", False: "Modest"})[phys]
        return nature, evs

    def _generate(self, e: PoolEntry) -> SetInfo:
        """Heuristic set when there is no data: best STAB per type, best coverage, Protect."""
        sp = self.dex.species[e.species_id]
        bs = sp["baseStats"]
        cat = "Physical" if bs["atk"] >= bs["spa"] else "Special"
        legal = self._legal_moves(e)
        scored = []
        for mid in legal:
            m = self.dex.moves.get(mid)
            if not m or m["category"] != cat or not m["basePower"] or m.get("isNonstandard"):
                continue
            if mid in AWKWARD_MOVES:
                continue
            if m.get("recoil") and m["basePower"] < 100 or (m.get("flags") or {}).get("charge") or (m.get("flags") or {}).get("recharge"):
                continue
            acc = 1.0 if m["accuracy"] is True else m["accuracy"] / 100
            stab = 1.5 if m["type"] in sp["types"] else 1.0
            spread = 0.85 if m["target"] in ("allAdjacentFoes",) else (0.6 if m["target"] == "allAdjacent" else 1.0)
            scored.append((m["basePower"] * acc * stab * (1.1 if spread != 1.0 else 1.0), mid, m["type"]))
        scored.sort(reverse=True)
        moves, types = [], set()
        for v, mid, t in scored:
            if t in types:
                continue
            moves.append(mid)
            types.add(t)
            if len(moves) == 3:
                break
        if "protect" in legal:
            moves.append("protect")
        nature, evs = self._default_spread(e)
        abilities = [(to_id(a), 1.0) for a in self.dex.species[e.party_id]["abilities"].values()]
        info = SetInfo(base=PokemonSet(species=e.species_id, item=e.mega_stone or "sitrusberry",
                                       ability=abilities[0][0], moves=moves[:4], nature=nature, evs=evs),
                       source="generated", moves=[(m, 1.0) for m in moves],
                       items=[(i, 1.0) for i in FALLBACK_ITEMS], abilities=abilities,
                       spreads=[(nature, evs, 1.0)])
        return info

    def team(self, species_ids: list[str], overrides: dict[str, PokemonSet] | None = None) -> list[PokemonSet]:
        """Sets for a group of Pokémon with item clause resolved (unique items, best usage first)."""
        overrides = overrides or {}
        infos = {sid: self.info(sid) for sid in species_ids}
        bases = {sid: overrides.get(sid) or infos[sid].base for sid in species_ids}
        items = assign_items({sid: ([(to_id(bases[sid].item), 10.0)] if sid in overrides else []) +
                              ([(self.pool[sid].mega_stone, 100.0)] if self.pool[sid].mega_stone else []) +
                              infos[sid].items for sid in species_ids}, self.dex)
        out: dict[str, PokemonSet] = {}
        for sid in species_ids:
            base, item = bases[sid], items[sid]
            moves = list(base.moves)
            if item.startswith("choice") and any(to_id(m) in PROTECT_MOVES for m in moves):
                alt = [m for m, _ in infos[sid].moves if m not in PROTECT_MOVES and m not in moves]
                moves = [m for m in moves if to_id(m) not in PROTECT_MOVES] + alt[:1]
            out[sid] = replace(base, item=item, moves=moves[:4])
        # team-aware moves: drop moves whose payoff needs a terrain/weather this team does not set
        from .team_context import adapt_sets
        sets, self.last_notes = adapt_sets([out[s] for s in species_ids], self.dex,
                                           {sid: infos[sid].moves for sid in species_ids}, locked=set(overrides),
                                           legal={sid: self._legal_moves(self.pool[sid]) for sid in species_ids})
        return sets

    def problems(self, s: PokemonSet) -> list[str]:
        return check_set(s, self.rules, self.dex)


def assign_items(prefs: dict[str, list[tuple[str, float]]], dex: Dex) -> dict[str, str]:
    """Item clause as an assignment problem: maximise total preference weight with unique items.
    prefs[sid] = ranked (item, weight); weights are relative within a Pokemon."""
    import numpy as np
    from scipy.optimize import linear_sum_assignment
    sids = list(prefs)
    cand: list[str] = []
    for sid in sids:
        for i, _ in prefs[sid]:
            if i and i not in cand:
                cand.append(i)
    for i in FALLBACK_ITEMS:
        if i not in cand and i in dex.items:
            cand.append(i)
    col = {i: k for k, i in enumerate(cand)}
    cost = np.full((len(sids), len(cand)), 1.0)
    for r, sid in enumerate(sids):
        for i in cand:  # small generic value for any fallback item, never another mon's mega stone
            if dex.items.get(i, {}).get("megaStone"):
                cost[r, col[i]] = 1e6
        for i, w in prefs[sid]:
            if i in col:
                cost[r, col[i]] = min(cost[r, col[i]], 1.0 - min(w, 100.0) if w <= 1 else -w)
    rows, cols = linear_sum_assignment(cost)
    return {sids[r]: cand[c] for r, c in zip(rows, cols)}


# ---------- Showdown paste import / export ----------
def export_set(s: PokemonSet, dex: Dex | None = None) -> str:
    dex = dex or get_dex()
    sp = dex.species[s.species]
    party = dex.species[dex.out_of_battle_form(s.species)]["name"]
    lines = [f"{party} @ {dex.items[to_id(s.item)]['name']}" if s.item else party]
    if s.ability:
        lines.append(f"Ability: {dex.abilities.get(to_id(s.ability), {}).get('name', s.ability)}")
    lines.append("Level: 50")
    evs = " / ".join(f"{v} {STAT_LABEL[k]}" for k, v in s.evs.items() if v)
    if evs:
        lines.append(f"EVs: {evs}")
    lines.append(f"{s.nature} Nature")
    ivs = " / ".join(f"{v} {STAT_LABEL[k]}" for k, v in s.ivs.items() if v != 31)
    if ivs:
        lines.append(f"IVs: {ivs}")
    for m in s.moves:
        lines.append(f"- {dex.moves.get(to_id(m), {}).get('name', m)}")
    return "\n".join(lines)


def export_team(sets: list[PokemonSet], dex: Dex | None = None) -> str:
    return "\n\n".join(export_set(s, dex) for s in sets)


def import_paste(text: str, dex: Dex | None = None) -> list[PokemonSet]:
    dex = dex or get_dex()
    sets = []
    for block in re.split(r"\n\s*\n", text.strip()):
        lines = [l.strip() for l in block.strip().splitlines() if l.strip()]
        if not lines:
            continue
        head = lines[0]
        item = ""
        if " @ " in head:
            head, item = head.split(" @ ", 1)
        head = re.sub(r"\s*\((M|F)\)\s*$", "", head)
        m = re.search(r"\(([^()]+)\)\s*$", head)  # "Nickname (Species)"
        name = m.group(1) if m and to_id(m.group(1)) in dex.species else head
        s = PokemonSet(species=to_id(name), item=item.strip())
        for l in lines[1:]:
            if l.startswith("Ability:"):
                s.ability = l.split(":", 1)[1].strip()
            elif l.startswith("EVs:"):
                s.evs = _parse_stats(l[4:])
            elif l.startswith("IVs:"):
                s.ivs = _parse_stats(l[4:])
            elif l.endswith("Nature"):
                s.nature = l.split()[0]
            elif l.startswith("- "):
                s.moves.append(l[2:].split("/")[0].strip())
        sets.append(s)
    return sets


def _parse_stats(text: str) -> dict[str, int]:
    rev = {v.lower(): k for k, v in STAT_LABEL.items()}
    out = {}
    for part in text.split("/"):
        bits = part.strip().split()
        if len(bits) == 2 and bits[1].lower() in rev:
            out[rev[bits[1].lower()]] = int(bits[0])
    return out
