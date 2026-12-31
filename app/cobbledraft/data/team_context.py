"""Team-aware move swaps.

Usage sets are per Pokémon: Armarouge runs Expanding Force on the ladder because 85% of them stand next to
Indeedee's Psychic Terrain. Put it on a team without a Psychic Terrain setter and the move is just a weak
Psychic attack. This module looks at what the team actually sets up (terrain, weather) and swaps moves whose
payoff needs something the team does not have, for the best legal move of the same type and category.

All conditions are data below; nothing here is specific to one Pokémon.
"""
from __future__ import annotations

from dataclasses import replace

from .dex import Dex, to_id
from .legality import PokemonSet

# what a team member can set up: by ability or by move
SETTERS = {
    "psychicterrain": {"abilities": {"psychicsurge"}, "moves": {"psychicterrain"}},
    "electricterrain": {"abilities": {"electricsurge", "hadronengine"}, "moves": {"electricterrain"}},
    "grassyterrain": {"abilities": {"grassysurge"}, "moves": {"grassyterrain"}},
    "mistyterrain": {"abilities": {"mistysurge"}, "moves": {"mistyterrain"}},
    "sun": {"abilities": {"drought", "orichalcumpulse", "desolateland"}, "moves": {"sunnyday"}},
    "rain": {"abilities": {"drizzle", "primordialsea"}, "moves": {"raindance"}},
    "sand": {"abilities": {"sandstream", "sandspit"}, "moves": {"sandstorm"}},
    "snow": {"abilities": {"snowwarning"}, "moves": {"snowscape", "hail"}},
}
TERRAINS = {"psychicterrain", "electricterrain", "grassyterrain", "mistyterrain"}
WEATHERS = {"sun", "rain", "sand", "snow"}

# move -> conditions of which at least one must be present on the team for the move to be worth its slot
NEEDS = {
    "expandingforce": {"psychicterrain"},
    "risingvoltage": {"electricterrain"},
    "grassyglide": {"grassyterrain"},
    "mistyexplosion": {"mistyterrain"},
    "terrainpulse": TERRAINS,
    "weatherball": WEATHERS,
    "solarbeam": {"sun"},
    "solarblade": {"sun"},
}
# a terrain setter on the team overwrites the others: two different terrains = unreliable, not absent
LABEL = {"psychicterrain": "Psychic Terrain", "electricterrain": "Electric Terrain", "grassyterrain": "Grassy Terrain",
         "mistyterrain": "Misty Terrain", "sun": "sun", "rain": "rain", "sand": "sand", "snow": "snow"}
# never pick these as a replacement (delayed, charge/recharge turns, self-KO, needs its own setup)
BAD_REPLACEMENTS = {"futuresight", "doomdesire", "hyperbeam", "gigaimpact", "skyattack", "meteorbeam", "focuspunch",
                    "explosion", "selfdestruct", "mistyexplosion", "dreameater", "belch", "lastresort", "synchronoise",
                    "steelroller", "ragingfury", "outrage", "thrash", "petaldance", "terablast"}   # no Tera in the league


def _abilities(s: PokemonSet, dex: Dex) -> set[str]:
    """The set's ability, plus the mega forme's ability (a mega set is stored with its pre-mega ability)."""
    out = {to_id(s.ability)}
    sp = dex.species.get(s.species) or {}
    if sp.get("isMega") or "-Mega" in sp.get("name", "") or s.species.endswith(("mega", "megax", "megay")):
        out |= {to_id(a) for a in (sp.get("abilities") or {}).values()}
    return out


def team_conditions(sets: list[PokemonSet], dex: Dex) -> dict[str, list[str]]:
    """condition -> names of the team members that set it up."""
    have: dict[str, list[str]] = {}
    for s in sets:
        abil, moves = _abilities(s, dex), {to_id(m) for m in s.moves}
        for cond, how in SETTERS.items():
            if abil & how["abilities"] or moves & how["moves"]:
                have.setdefault(cond, []).append((dex.species.get(s.species) or {}).get("name", s.species))
    return have


def _replacement(s: PokemonSet, old: str, dex: Dex, have: set[str], ranked: list[tuple[str, float]],
                 learn: set[str] | None = None) -> str | None:
    """Best legal move of the same type and category: usage-ranked first if it is a real attack, else by power."""
    mv = dex.moves.get(old) or {}
    learn = learn if learn is not None else dex.learnset(s.species)
    taken = {to_id(m) for m in s.moves}

    def ok(m: str) -> bool:
        d = dex.moves.get(m) or {}
        return (m in learn and m not in taken and m not in BAD_REPLACEMENTS and d.get("type") == mv.get("type")
                and d.get("category") == mv.get("category") and (d.get("basePower") or 0) >= 60
                and not (NEEDS.get(m) and not (NEEDS[m] & have)) and not d.get("isZ") and not d.get("isMax")
                and not (d.get("flags") or {}).get("charge") and not (d.get("flags") or {}).get("recharge"))

    def power(m: str) -> float:
        d = dex.moves[m]
        acc = 1.0 if d.get("accuracy") is True else (d.get("accuracy") or 100) / 100
        # doubles: hitting both foes (at 75%) is worth a bit more; also hitting your own partner is worth less
        tgt = {"allAdjacentFoes": 1.15, "allAdjacent": 0.75}.get(d.get("target"), 1.0)
        return (d.get("basePower") or 0) * acc * tgt

    used = {m for m, w in ranked if w >= 0.005}
    cands = [m for m in learn if ok(m)]
    # strongest legal move; moves real players run on this Pokémon get a small bonus (proven, usually better coverage)
    return max(cands, key=lambda m: power(m) * (1.1 if m in used else 1.0)) if cands else None


def adapt_sets(sets: list[PokemonSet], dex: Dex, ranked_moves: dict[str, list[tuple[str, float]]] | None = None,
               locked: set[str] | None = None, legal: dict[str, set[str]] | None = None) -> tuple[list[PokemonSet], list[dict]]:
    """Swap moves whose condition the team cannot provide. locked: species whose sets the user chose (left alone).
    Returns (new sets, notes)."""
    ranked_moves, locked = ranked_moves or {}, locked or set()
    have = team_conditions(sets, dex)
    out, notes = [], []
    for s in sets:
        if s.species in locked:
            out.append(s)
            continue
        moves = list(s.moves)
        for i, m in enumerate(moves):
            need = NEEDS.get(to_id(m))
            if not need or need & set(have):
                continue
            new = _replacement(replace(s, moves=moves), to_id(m), dex, set(have), ranked_moves.get(s.species, []),
                               (legal or {}).get(s.species))
            if not new:
                continue
            moves[i] = new
            notes.append({"species": (dex.species.get(s.species) or {}).get("name", s.species),
                          "old": dex.moves.get(to_id(m), {}).get("name", m), "new": dex.moves[new]["name"],
                          "reason": f"no {' / '.join(sorted(LABEL[c] for c in need))} on this team"})
        out.append(replace(s, moves=moves))
    # note clashing terrains (two setters overwrite each other) without changing anything
    terr = [c for c in have if c in TERRAINS]
    if len(terr) > 1:
        notes.append({"species": "", "old": "", "new": "",
                      "reason": "terrain clash: " + ", ".join(f"{LABEL[c]} ({'/'.join(have[c])})" for c in terr) + " overwrite each other"})
    return out, notes
