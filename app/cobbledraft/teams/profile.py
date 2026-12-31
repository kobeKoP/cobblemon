"""Team profile: everything a player needs to know about one roster, computed from data.

- roles / abilities per member         (from the sets: moves, ability, item)
- type weakness chart + coverage gaps   (type chart incl. immunity/absorb abilities, battle forms)
- speed tiers                           (real level-50 stats from the sets, Tailwind / Trick Room view)
- threats from the pool                 (damage calc of every other draftable Pokémon vs this roster)
- draft plan                            (simulated snake drafts from your seat: availability per pick)
- backups                               (similar Pokémon if a pick gets sniped)
- game plan + watch-outs                (leads/cores, archetype plans, counters present in the pool)
"""
from __future__ import annotations

import math
import random
from collections import Counter
from dataclasses import dataclass, field

import numpy as np

from ..data.dex import Dex, to_id
from ..data.legality import PokemonSet
from ..data.pool import PoolEntry
from ..data.rules import Rules
from ..data.sets import SetLibrary, export_team

TYPES = ["Normal", "Fire", "Water", "Electric", "Grass", "Ice", "Fighting", "Poison", "Ground", "Flying",
         "Psychic", "Bug", "Rock", "Ghost", "Dragon", "Dark", "Steel", "Fairy"]

ROLE_MOVES = {
    "Tailwind": {"tailwind"},
    "Trick Room": {"trickroom"},
    "Fake Out": {"fakeout"},
    "Redirection": {"followme", "ragepowder", "spotlight"},
    "Speed control": {"icywind", "electroweb", "bulldoze", "rocktomb", "thunderwave", "scaryface", "nuzzle", "glare"},
    "Priority": {"suckerpunch", "extremespeed", "grassyglide", "aquajet", "iceshard", "bulletpunch", "machpunch",
                 "shadowsneak", "vacuumwave", "firstimpression", "jetpunch", "quickattack", "accelerock"},
    "Pivot": {"uturn", "voltswitch", "flipturn", "partingshot", "teleport", "chillyreception", "shedtail"},
    "Setup": {"swordsdance", "dragondance", "calmmind", "nastyplot", "quiverdance", "bulkup", "shellsmash",
              "bellydrum", "coil", "shiftgear", "victorydance", "tidyup", "geomancy", "agility", "irondefense"},
    "Sleep": {"spore", "sleeppowder", "yawn", "hypnosis", "lovelykiss", "sing"},
    "Burn / paralysis": {"willowisp", "thunderwave", "nuzzle", "glare", "toxic"},
    "Screens": {"reflect", "lightscreen", "auroraveil"},
    "Wide Guard": {"wideguard"},
    "Helping Hand": {"helpinghand"},
    "Taunt / Encore": {"taunt", "encore", "imprison"},
    "Recovery": {"recover", "roost", "slackoff", "synthesis", "moonlight", "softboiled", "milkdrink", "strengthsap",
                 "shoreup", "morningsun", "lifedew", "junglehealing"},
    "Perish Song": {"perishsong"},
}
ROLE_ABILITIES = {
    "Intimidate": {"intimidate"},
    "Weather": {"drizzle", "drought", "sandstream", "snowwarning", "orichalcumpulse", "desolateland", "primordialsea"},
    "Terrain": {"psychicsurge", "grassysurge", "electricsurge", "mistysurge", "hadronengine"},
    "Prankster": {"prankster"},
    "Redirection": {"lightningrod", "stormdrain"},
}
# ability -> {attacking type: multiplier override}
ABILITY_TYPE = {
    "levitate": {"Ground": 0}, "flashfire": {"Fire": 0}, "wellbakedbody": {"Fire": 0}, "waterabsorb": {"Water": 0},
    "stormdrain": {"Water": 0}, "dryskin": {"Water": 0, "Fire": 1.25}, "voltabsorb": {"Electric": 0},
    "lightningrod": {"Electric": 0}, "motordrive": {"Electric": 0}, "sapsipper": {"Grass": 0}, "eartheater": {"Ground": 0},
    "thickfat": {"Fire": 0.5, "Ice": 0.5}, "heatproof": {"Fire": 0.5}, "waterbubble": {"Fire": 0.5},
    "purifyingsalt": {"Ghost": 0.5}, "fluffy": {"Fire": 2},
}
STYLE_PRIORITY = ["trickroom", "rain", "sun", "sand", "snow", "tailwind", "psyterrain", "perishtrap", "setup",
                  "redirection", "fakeout_pressure", "grassyterrain", "speedcontrol_spread", "spread_offense"]
STYLE_LABEL = {
    "trickroom": "Trick Room", "rain": "Rain", "sun": "Sun", "sand": "Sand", "snow": "Snow",
    "psyterrain": "Psychic Terrain", "grassyterrain": "Grassy Terrain", "perishtrap": "Perish Trap",
    "tailwind": "Tailwind Offense", "setup": "Setup Sweep", "redirection": "Redirection Setup",
    "fakeout_pressure": "Fake Out Balance", "speedcontrol_spread": "Speed-Control Balance",
    "spread_offense": "Spread Offense",
}


def battle_species(dex: Dex, e: PoolEntry) -> dict:
    return dex.species[e.species_id]


def ability_of(dex: Dex, e: PoolEntry, s: PokemonSet) -> str:
    sp = battle_species(dex, e)
    if sp.get("isMega"):
        return to_id(list(sp["abilities"].values())[0])
    return to_id(s.ability)


def stat_at(base: int, ev: int = 0, iv: int = 31, level: int = 50, nature_mult: float = 1.0, hp: bool = False) -> int:
    core = (2 * base + iv + ev // 4) * level // 100
    return core + level + 10 if hp else math.floor((core + 5) * nature_mult)


NATURE_SPE = {"timid": 1.1, "jolly": 1.1, "hasty": 1.1, "naive": 1.1, "brave": 0.9, "quiet": 0.9, "relaxed": 0.9, "sassy": 0.9}


def speed_of(dex: Dex, e: PoolEntry, s: PokemonSet, level: int = 50) -> int:
    base = battle_species(dex, e)["baseStats"]["spe"]
    return stat_at(base, s.evs.get("spe", 0), s.ivs.get("spe", 31), level, NATURE_SPE.get(to_id(s.nature), 1.0))


def roles_of(dex: Dex, e: PoolEntry, s: PokemonSet) -> list[str]:
    mv = {to_id(m) for m in s.moves}
    ab = ability_of(dex, e, s)
    roles = [r for r, ids in ROLE_MOVES.items() if mv & ids]
    roles += [r for r, ids in ROLE_ABILITIES.items() if ab in ids and r not in roles]
    if any(dex.moves.get(m, {}).get("target") in ("allAdjacentFoes", "allAdjacent") and
           dex.moves.get(m, {}).get("category") != "Status" for m in mv):
        roles.append("Spread attacks")
    bs = battle_species(dex, e)["baseStats"]
    if not any(r in roles for r in ("Tailwind", "Trick Room", "Fake Out", "Redirection", "Screens", "Helping Hand")):
        roles.append("Physical attacker" if bs["atk"] >= bs["spa"] else "Special attacker")
    return roles


def type_multiplier(dex: Dex, atk: str, e: PoolEntry, s: PokemonSet) -> float:
    m = dex.effectiveness(atk, battle_species(dex, e)["types"])
    over = ABILITY_TYPE.get(ability_of(dex, e, s), {})
    if atk in over:
        m = 0 if over[atk] == 0 else m * over[atk]
    if to_id(s.item) == "airballoon" and atk == "Ground":
        m = 0
    return m


@dataclass
class TypeRow:
    type: str
    mult: list[float]

    @property
    def weak(self) -> int:
        return sum(m > 1 for m in self.mult)

    @property
    def resist(self) -> int:
        return sum(0 < m < 1 for m in self.mult)

    @property
    def immune(self) -> int:
        return sum(m == 0 for m in self.mult)

    @property
    def net(self) -> int:
        return self.weak - self.resist - self.immune


def type_chart(dex: Dex, roster: list[PoolEntry], sets: list[PokemonSet]) -> list[TypeRow]:
    return [TypeRow(t, [type_multiplier(dex, t, e, s) for e, s in zip(roster, sets)]) for t in TYPES]


def coverage_gaps(dex: Dex, sets: list[PokemonSet]) -> list[str]:
    """Defending types no member hits super-effectively with a damaging move."""
    atk_types = set()
    for s in sets:
        for m in s.moves:
            mv = dex.moves.get(to_id(m), {})
            if mv.get("category") != "Status" and mv.get("basePower", 0) > 0:
                atk_types.add(mv["type"])
    return [t for t in TYPES if not any(dex.effectiveness(a, [t]) > 1 for a in atk_types)]


@dataclass
class Threat:
    entry: PoolEntry
    score: float
    hits: list[tuple[str, float, str]]      # (our member, damage fraction, move)
    outspeeds: int
    answer: tuple[str, float, str] | None   # our best hit on it
    speed: int


def threats(ev, roster: list[PoolEntry], pool: list[PoolEntry], top: int = 10, chunk: int = 24) -> list[Threat]:
    """Every other draftable Pokémon vs this roster (damage calc, battle forms, real sets)."""
    lines = {e.line for e in roster}
    others = [e for e in pool if e.line not in lines and e.allowed]
    mine = ev.paste(roster)
    out = []
    for k in range(0, len(others), chunk):
        part = others[k:k + chunk]
        mu = ev.sim.matchups(ev.paste(part), mine)
        off, deff = np.array(mu["off"]), np.array(mu["def"])
        spe_t, spe_m = np.array(mu["speedA"]), np.array(mu["speedB"])
        for i, e in enumerate(part):
            o = np.minimum(off[i], 1.2)
            faster = spe_t[i] > spe_m
            ohko_fast = int(((o >= 1.0) & faster).sum())
            two_hko = int((o >= 0.5).sum())
            ans_j = int(np.argmax(deff[i]))
            answer = float(min(deff[i][ans_j], 1.2))
            score = float(np.mean(np.minimum(o, 1.0)) + 0.12 * ohko_fast + 0.04 * two_hko - 0.5 * min(answer, 1.0)
                          + 0.1 * faster.mean())
            hits = sorted(((roster[j].name, float(off[i][j]), mu["offMove"][i][j] or "-") for j in range(len(roster))),
                          key=lambda x: -x[1])
            out.append(Threat(e, score, hits[:4], int(faster.sum()),
                              (roster[ans_j].name, float(deff[i][ans_j]), mu["defMove"][i][ans_j] or "-"), int(spe_t[i])))
    out.sort(key=lambda t: -t.score)
    return out[:top]


# ------------------------------------------------------------------ draft plan
def my_pick_numbers(rules: Rules, seat: int) -> list[int]:
    """Overall pick numbers (1-based) of seat (0-based) in the snake draft."""
    from ..optimise.draftsim import snake_order
    order = snake_order(rules.draft.players, rules.draft.roster_max, rules.draft.type)
    return [i + 1 for i, s in enumerate(order) if s == seat]


def availability(rules: Rules, pool: list[PoolEntry], quality: dict[str, float], roster: list[PoolEntry], seat: int,
                 sims: int = 300, seed: int = 0, taken: dict[int, list[PoolEntry]] | None = None) -> dict[str, list[float]]:
    """P(member still available at each of my picks) if I do not take it earlier.
    Other seats are draft bots (quality - price, noise); my own seat drafts around the roster."""
    from ..optimise.draftsim import DraftBot, snake_order
    n = rules.draft.players
    order = snake_order(n, rules.draft.roster_max, rules.draft.type)
    mine_at = [i for i, s in enumerate(order) if s == seat]
    want = {e.species_id for e in roster}
    gone_at = {sid: [] for sid in want}
    rng = random.Random(seed)
    for _ in range(sims):
        bots = [DraftBot(lam=rng.uniform(0.006, 0.018), noise=rng.uniform(0.03, 0.1), max_megas=rng.choice([1, 2, 2]))
                for _ in range(n)]
        rosters = {i: list((taken or {}).get(i, [])) for i in range(n)}
        gone = {e.species_id for r in rosters.values() for e in r}
        mine_ids = {e.species_id for e in (taken or {}).get(seat, [])}
        when = {sid: (-1 if sid in gone and sid not in mine_ids else None) for sid in want}  # own picks are never gone
        targets = {i: rng.randint(rules.draft.roster_min, rules.draft.roster_max) for i in range(n)}
        done = {i: len(rosters[i]) for i in range(n)}
        for t, s in enumerate(order):
            if done[s] > 0:  # already-made picks consume the first slots of that seat
                done[s] -= 1
                continue
            if len(rosters[s]) >= targets[s]:
                continue
            avail = [e for e in pool if e.species_id not in gone and (s != seat or e.species_id not in want)]
            e = bots[s].pick(rng, avail, rosters[s], rules, quality, targets[s])
            if e is None:
                continue
            rosters[s].append(e)
            gone.add(e.species_id)
            if e.species_id in when and when[e.species_id] is None:
                when[e.species_id] = t
        for sid, t in when.items():
            gone_at[sid].append(10 ** 6 if t is None else t)
    return {sid: [float(np.mean([g > p for g in gone_at[sid]])) for p in mine_at] for sid in want}


@dataclass
class PickStep:
    round: int
    pick_no: int
    entry: PoolEntry
    available: float          # P(still there at this pick)
    gone_next: float          # P(gone before my following pick)
    backups: list[PoolEntry] = field(default_factory=list)


def draft_plan(rules: Rules, pool: list[PoolEntry], quality: dict[str, float], roster: list[PoolEntry],
               importance: dict[str, float], seat: int, sims: int = 300,
               taken: dict[int, list[PoolEntry]] | None = None, dex: Dex | None = None,
               lib: SetLibrary | None = None) -> tuple[list[PickStep], dict[str, list[float]]]:
    """Pick order: at each of my picks take the member whose loss would hurt most
    (importance x P(gone before my next pick)), among those still likely available."""
    avail = availability(rules, pool, quality, roster, seat, sims, taken=taken)
    picks = my_pick_numbers(rules, seat)
    left = list(roster)
    plan = []
    own = [e for e in roster if e.species_id in {x.species_id for x in (taken or {}).get(seat, [])}]
    for r, e in enumerate(own[:len(picks)]):  # already drafted: they fill my first picks
        step = PickStep(r + 1, picks[r], e, 1.0, 0.0)
        plan.append(step)
        left.remove(e)
    for r in range(len(own), len(roster)):
        if r >= len(picks):
            break

        def urgency(e):
            # expected loss if I wait one more pick: importance x P(there now) x P(gone by my next pick | there now)
            a = avail[e.species_id]
            now = a[r] if r < len(a) else 0
            nxt = a[r + 1] if r + 1 < len(a) else 0
            imp = importance.get(e.species_id, 0.5)
            return imp * (now - nxt) + 0.02 * imp * now + 0.001 * now
        e = max(left, key=urgency)
        a = avail[e.species_id]
        step = PickStep(r + 1, picks[r], e, a[r], (a[r] - (a[r + 1] if r + 1 < len(a) else 0)) / max(a[r], 1e-9))
        if dex is not None and lib is not None:
            step.backups = alternatives(dex, lib, quality, e, roster, pool)
        plan.append(step)
        left.remove(e)
    return plan, avail


def draftability(plan: list[PickStep]) -> tuple[float, float]:
    """(expected number of roster members you actually get, P(all of them)) following the plan.
    Treats the per-pick availabilities as independent (an approximation)."""
    return float(sum(p.available for p in plan)), float(np.prod([p.available for p in plan])) if plan else 0.0


def alternatives(dex: Dex, lib: SetLibrary, quality: dict[str, float], e: PoolEntry, roster: list[PoolEntry],
                 pool: list[PoolEntry], n: int = 3) -> list[PoolEntry]:
    """Replacements with a similar job if `e` gets sniped: shared roles and types, similar speed/price."""
    s0 = lib.info(e.species_id).base
    roles0 = set(roles_of(dex, e, s0))
    types0 = set(battle_species(dex, e)["types"])
    spe0 = battle_species(dex, e)["baseStats"]["spe"]
    lines = {x.line for x in roster if x is not e}
    budget_room = e.points + 3
    cands = []
    for c in pool:
        if c.line in lines or c.line == e.line or not c.allowed or c.points > budget_room:
            continue
        if c.is_mega and not e.is_mega and sum(x.is_mega for x in roster) >= 2:
            continue
        s = lib.info(c.species_id).base
        r = set(roles_of(dex, c, s))
        t = set(battle_species(dex, c)["types"])
        spe = battle_species(dex, c)["baseStats"]["spe"]
        sim = (len(roles0 & r) / max(1, len(roles0)) + 0.35 * len(types0 & t) - abs(spe - spe0) / 150
               + 1.2 * quality[c.species_id] - 0.02 * abs(c.points - e.points))
        cands.append((sim, c))
    cands.sort(key=lambda x: -x[0])
    return [c for _, c in cands[:n]]


# ------------------------------------------------------------------ plans and warnings
def team_style(archetypes: list[dict]) -> str | None:
    ids = {a["id"] for a in archetypes}
    return next((a for a in STYLE_PRIORITY if a in ids), None)


def team_name(dex: Dex, core: list[PoolEntry], roster: list[PoolEntry], archetypes: list[dict],
              quality: dict[str, float], taken_names: set[str] | None = None) -> str:
    style = team_style(archetypes)
    label = STYLE_LABEL.get(style, "Balance")
    mega = next((e for e in core if e.is_mega), None) or next((e for e in roster if e.is_mega), None)
    ace = mega or max(core or roster, key=lambda e: quality.get(e.species_id, 0))
    name = f"{ace.name} {label}"
    if taken_names and name in taken_names:
        second = max((e for e in (core or roster) if e is not ace), key=lambda e: quality.get(e.species_id, 0))
        name = f"{ace.name} + {second.name} {label}"
    return name


def short_name(name: str) -> str:
    return name.replace("Mega ", "M-")


def one_liner(dex: Dex, lib: SetLibrary, core: list[PoolEntry], leads: list[PoolEntry], archetypes: list[dict]) -> str:
    """One-sentence battle plan from the core 4: who leads, what they do, who cleans up."""
    sets = {e.species_id: lib.info(e.species_id).base for e in core}
    roles = {e.species_id: roles_of(dex, e, sets[e.species_id]) for e in core}
    lead_bits = []
    for e in leads:
        r = roles[e.species_id]
        job = next((x for x in ("Fake Out", "Tailwind", "Trick Room", "Redirection", "Intimidate", "Speed control", "Sleep",
                                "Weather", "Terrain") if x in r), None)
        lead_bits.append(f"{e.name}" + (f" ({job})" if job else ""))
    back = [e for e in core if e not in leads]
    attackers = sorted(back, key=lambda e: -max(dex.species[e.species_id]["baseStats"]["atk"],
                                               dex.species[e.species_id]["baseStats"]["spa"]))
    style = team_style(archetypes)
    plan = {
        "trickroom": "set Trick Room turn 1 and let the slow hitters move first",
        "tailwind": "set Tailwind and out-speed everything for 4 turns",
        "rain": "rain boosts the Water attacks", "sun": "sun powers up the Fire attacks", "sand": "sand chips and shields the Rock types",
        "snow": "snow + Aurora Veil halves damage", "fakeout_pressure": "Fake Out and Intimidate control the tempo",
        "redirection": "redirect attacks while the partner sets up", "setup": "boost up behind support, then sweep",
        "psyterrain": "Psychic Terrain blocks priority and powers Psychic moves",
        "grassyterrain": "Grassy Terrain gives priority Grassy Glide and heals", "perishtrap": "trap and Perish Song",
        "speedcontrol_spread": "speed drops then spread damage", "spread_offense": "spread moves hit both foes every turn",
    }.get(style, "trade hits with the strongest matchups")
    tail = f"; {attackers[0].name} cleans up" if attackers else ""
    return f"Lead {' + '.join(lead_bits)}: {plan}{tail}."


def watch_outs(dex: Dex, lib: SetLibrary, rules: Rules, roster: list[PoolEntry], sets: list[PokemonSet],
               archetypes: list[dict], chart: list[TypeRow], threat_list: list[Threat], pool: list[PoolEntry]) -> list[str]:
    tips = []
    lines = {e.line for e in roster}
    others = [e for e in pool if e.line not in lines and e.allowed]

    def pool_with(pred, n=4):
        hits = [e for e in others if pred(e, lib.info(e.species_id).base)]
        hits.sort(key=lambda e: -lib.viability(e.species_id))
        return ", ".join(e.name for e in hits[:n])

    style_ids = {a["id"] for a in archetypes}
    mv = lambda s: {to_id(m) for m in s.moves}  # noqa: E731
    if "tailwind" in style_ids:
        trs = pool_with(lambda e, s: "trickroom" in mv(s))
        if trs:
            tips.append(f"**Trick Room flips your Tailwind plan.** Setters in the pool: {trs}. Fake Out / Taunt / "
                        f"double-target the setter, or Protect and stall the 4 turns.")
    if "trickroom" in style_ids:
        tw = pool_with(lambda e, s: "taunt" in mv(s) or "imprison" in mv(s))
        tips.append(f"**Your Trick Room setter is the target.** Taunt users in the pool: {tw or '-'}; "
                    f"Fake Out on the setter is the standard answer, so keep a second setter or Follow Me ready.")
    fakeouts = pool_with(lambda e, s: "fakeout" in mv(s))
    setters = [e.name for e, s in zip(roster, sets) if mv(s) & {"tailwind", "trickroom"}]
    if setters and fakeouts:
        tips.append(f"**Fake Out on your speed-control setter** ({', '.join(setters)}): {fakeouts} carry Fake Out. "
                    f"Lead the setter with a partner that threatens the Fake Out user, or set up turn 2.")
    phys = [e.name for e, s in zip(roster, sets) if dex.species[e.species_id]["baseStats"]["atk"] >
            dex.species[e.species_id]["baseStats"]["spa"] + 15 and ability_of(dex, e, s) not in ("defiant", "competitive", "clearbody", "innerfocus")]
    intims = pool_with(lambda e, s: ability_of(dex, e, s) == "intimidate")
    if len(phys) >= 4 and intims:
        tips.append(f"**Intimidate hurts you**: {len(phys)} physical attackers ({', '.join(phys[:5])}). "
                    f"Intimidate users in the pool: {intims}.")
    weather = {"rain": "drizzle", "sun": "drought", "sand": "sandstream", "snow": "snowwarning"}
    for w, ab in weather.items():
        if w in style_ids:
            rivals = pool_with(lambda e, s, ab=ab: ability_of(dex, e, s) in set(weather.values()) - {ab})
            if rivals:
                tips.append(f"**Weather war**: your {w} can be overwritten by {rivals}. Switch your setter back in to reset it.")
    for row in chart:
        if row.weak >= max(3, len(roster) // 3) and row.resist + row.immune <= 1:
            weak = [e.name for e, m in zip(roster, row.mult) if m > 1]
            tips.append(f"**{row.type} is a hole**: {row.weak} of {len(roster)} are weak ({', '.join(weak[:5])}) and only "
                        f"{row.resist + row.immune} resist.")
    megas = [e.name for e in roster if e.is_mega]
    if len(megas) > rules.gimmicks.max_mega_per_battle:
        tips.append(f"**Only {rules.gimmicks.max_mega_per_battle} Mega per battle**: bring one of {', '.join(megas)} "
                    f"and treat the other as a normal Pokémon (or leave it home).")
    for t in threat_list[:3]:
        victims = [f"{n} ({100 * f:.0f}%)" for n, f, _ in t.hits if f >= 0.5][:3]
        if victims:
            tips.append(f"**{t.entry.name}** ({t.speed} Spe) hits {', '.join(victims)}; your best answer is "
                        f"{t.answer[0]} with {t.answer[2]} ({100 * t.answer[1]:.0f}%).")
    if rules.clauses.sleep_clause:
        sleepers = [e.name for e, s in zip(roster, sets) if mv(s) & ROLE_MOVES["Sleep"]]
        if sleepers:
            tips.append(f"**Sleep clause**: only one opposing Pokémon can be put to sleep at a time ({', '.join(sleepers)}).")
    return tips


def importance_from(comps, roster: list[PoolEntry], quality: dict[str, float]) -> dict[str, float]:
    """How much each member matters: appearances in the top compositions + quality."""
    cnt = Counter(e.species_id for c in comps for e in c.members)
    top = max(cnt.values()) if cnt else 1
    return {e.species_id: 0.6 * cnt.get(e.species_id, 0) / top + 0.4 * quality.get(e.species_id, 0) for e in roster}


def paste_for(lib: SetLibrary, roster: list[PoolEntry]) -> str:
    return export_team(lib.team([e.species_id for e in roster]), lib.dex)


def turn_one(dex: Dex, lib: SetLibrary, leads: list[PoolEntry], back: list[PoolEntry]) -> list[str]:
    """Plain-language turn-1 instructions for the lead pair."""
    out = []
    for e in leads:
        s = lib.info(e.species_id).base
        r = roles_of(dex, e, s)
        mv = [dex.moves.get(to_id(m), {}).get("name", m) for m in s.moves]
        if e.is_mega:
            out.append(f"**{e.name}**: Mega Evolve immediately.")
        if "Fake Out" in r:
            out.append(f"**{e.name}**: Fake Out their speed-control setter (or the biggest attacker if there is none). "
                       f"Not into Ghost types, Inner Focus or Armor Tail / Psychic Terrain.")
        elif "Tailwind" in r:
            out.append(f"**{e.name}**: Tailwind turn 1 (Protect instead if both foes can KO it before it moves).")
        elif "Trick Room" in r:
            out.append(f"**{e.name}**: Trick Room turn 1; the partner covers it (Fake Out / redirection / attack the Taunt user).")
        elif "Redirection" in r:
            out.append(f"**{e.name}**: Follow Me / Rage Powder to keep attacks off the partner while it sets up or attacks.")
        elif "Sleep" in r:
            out.append(f"**{e.name}**: put the biggest threat to sleep (sleep clause: one at a time).")
        else:
            best = [m for m in mv if dex.moves.get(to_id(m), {}).get("category") != "Status"]
            out.append(f"**{e.name}**: attack the biggest threat ({', '.join(best[:2])}); double up on anything you can KO together.")
    if back:
        out.append(f"Back line: {', '.join(e.name for e in back)}. Switch them in after a KO, or when a lead is threatened and the "
                   f"back-liner resists the hit.")
    return out
