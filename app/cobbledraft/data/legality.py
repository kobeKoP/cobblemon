"""Legality checks driven entirely by Rules + the dex. Returns lists of human-readable problems."""
from __future__ import annotations

from collections import Counter
from dataclasses import dataclass, field

from .dex import Dex, get_dex, to_id
from .pool import PoolEntry
from .rules import Rules


@dataclass
class PokemonSet:
    species: str                 # showdown species id of the party form OR the mega forme (pool entry species_id)
    item: str = ""
    ability: str = ""
    moves: list[str] = field(default_factory=list)
    nature: str = "Serious"
    evs: dict[str, int] = field(default_factory=dict)
    ivs: dict[str, int] = field(default_factory=dict)


def check_roster(roster: list[PoolEntry], rules: Rules, dex: Dex | None = None, check_size: bool = True) -> list[str]:
    dex = dex or get_dex()
    problems: list[str] = []
    pts = sum(e.points for e in roster)
    if pts > rules.draft.budget:
        problems.append(f"over budget: {pts} > {rules.draft.budget}")
    if check_size and not (rules.draft.roster_min <= len(roster) <= rules.draft.roster_max):
        problems.append(f"roster size {len(roster)} not in [{rules.draft.roster_min}, {rules.draft.roster_max}]")
    problems += _species_clause([e.species_id for e in roster], rules, dex)
    for e in roster:
        if not e.allowed:
            problems.append(f"{e.name} is not ALLOWED on the draftboard")
    return problems


def _species_clause(species_ids: list[str], rules: Rules, dex: Dex) -> list[str]:
    mode = rules.clauses.species_clause
    if mode == "none":
        return []
    key = (lambda s: dex.line_root(s)) if mode == "evolution_line" else (lambda s: to_id(dex.species[dex.out_of_battle_form(s)]["baseSpecies"]))
    counts = Counter(key(s) for s in species_ids)
    return [f"species clause: {n} Pokémon from the '{line}' line" for line, n in counts.items() if n > 1]


def check_team(sets: list[PokemonSet], rules: Rules, dex: Dex | None = None) -> list[str]:
    """Checks a brought team (e.g. 6 sets) for clause/ban/set legality."""
    dex = dex or get_dex()
    problems = _species_clause([s.species for s in sets], rules, dex)
    items = [to_id(s.item) for s in sets if s.item]
    if rules.clauses.item_clause:
        for item, n in Counter(items).items():
            if n > rules.clauses.item_clause:
                problems.append(f"item clause: {dex.items.get(item, {}).get('name', item)} x{n}")
    for s in sets:
        problems += check_set(s, rules, dex)
    return problems


EVASION_ITEMS = {"brightpowder", "laxincense"}
EVASION_MOVES = {"doubleteam", "minimize", "acupressure"}
EVASION_ABILITIES = {"sandveil", "snowcloak"}
OHKO_MOVES = {"fissure", "sheercold", "guillotine", "horndrill"}


def clause_bans(rules: Rules) -> tuple[set[str], set[str], set[str]]:
    """(items, moves, abilities) banned by the rules' explicit lists plus the enabled clauses."""
    items = {to_id(i) for i in rules.banned.items}
    moves = {to_id(m) for m in rules.banned.moves}
    abilities = {to_id(a) for a in rules.banned.abilities}
    if rules.clauses.evasion_clause:
        items |= EVASION_ITEMS
        moves |= EVASION_MOVES
        abilities |= EVASION_ABILITIES
    if rules.clauses.ohko_clause:
        moves |= OHKO_MOVES
    if not rules.gimmicks.tera:
        items |= {"teracrystal"}
    return items, moves, abilities


def check_set(s: PokemonSet, rules: Rules, dex: Dex | None = None) -> list[str]:
    dex = dex or get_dex()
    p: list[str] = []
    ban_items, ban_moves, ban_abilities = clause_bans(rules)
    sp = dex.species.get(s.species)
    if sp is None:
        return [f"unknown species {s.species}"]
    name = sp["name"]
    party = dex.out_of_battle_form(s.species)
    if to_id(name) in {to_id(b) for b in rules.banned.species} or party in {to_id(b) for b in rules.banned.species}:
        p.append(f"{name} is banned")
    item = to_id(s.item)
    if sp.get("isMega") and sp.get("requiredItem") and item != to_id(sp["requiredItem"]):
        p.append(f"{name} must hold {sp['requiredItem']}")
    if item and item not in dex.items:
        p.append(f"{name}: unknown item {s.item}")
    if item in ban_items:
        p.append(f"{name}: item {s.item} banned")
    if not rules.gimmicks.mega and item and dex.items.get(item, {}).get("megaStone"):
        p.append(f"{name}: megas not allowed")
    ab = to_id(s.ability)
    party_abilities = {to_id(a) for a in dex.species[party]["abilities"].values()}
    if ab and ab not in party_abilities and ab not in {to_id(a) for a in sp["abilities"].values()}:
        p.append(f"{name}: ability {s.ability} not available")
    if ab in ban_abilities:
        p.append(f"{name}: ability {s.ability} banned")
    if len(s.moves) > 4:
        p.append(f"{name}: more than 4 moves")
    learnable = dex.learnset(s.species) | dex.learnset(party)
    for m in s.moves:
        mid = to_id(m)
        if mid not in dex.moves:
            p.append(f"{name}: unknown move {m}")
        elif mid not in learnable:
            p.append(f"{name}: cannot learn {m}")
        if mid in ban_moves:
            p.append(f"{name}: move {m} banned")
    if len({to_id(m) for m in s.moves}) != len(s.moves):
        p.append(f"{name}: duplicate moves")
    if sum(s.evs.values()) > 510 or any(v > 252 for v in s.evs.values()):
        p.append(f"{name}: illegal EVs")
    for combo in rules.banned_combos:
        hit = True
        if combo.item and to_id(combo.item) != item:
            hit = False
        if combo.item_is_berry and not dex.items.get(item, {}).get("isBerry"):
            hit = False
        if combo.move and to_id(combo.move) not in {to_id(m) for m in s.moves}:
            hit = False
        if combo.ability and to_id(combo.ability) != ab:
            hit = False
        if hit:
            p.append(f"{name}: banned combo ({combo.name})")
    return p
