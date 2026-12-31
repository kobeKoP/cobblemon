import numpy as np
import pytest

from cobbledraft.analysis.stats import best_of, bradley_terry, solve_matrix_game, wilson
from cobbledraft.data.dex import get_dex, to_id
from cobbledraft.data.legality import PokemonSet, check_roster, check_set, check_team
from cobbledraft.data.pool import load_pool
from cobbledraft.data.rules import load_rules


@pytest.fixture(scope="module")
def rules():
    return load_rules("season4")


@pytest.fixture(scope="module")
def pool(rules):
    entries, unmapped = load_pool(rules)
    return {to_id(e.name): e for e in entries}, unmapped


def test_every_allowed_csv_row_maps(pool):
    entries, unmapped = pool
    assert unmapped == []
    assert len(entries) == 337  # 338 ALLOWED - Ditto? (no: Ditto is DISABLED) -> check below
    assert to_id("Ditto") not in entries


def test_mega_mapping(pool):
    e = pool[0]
    assert e[to_id("Mega Floette")].species_id == "floettemega"
    assert e[to_id("Mega Floette")].party_id == "floetteeternal"
    assert e[to_id("Mega Floette")].mega_stone == "floettite"
    assert e[to_id("Mega Charizard Y")].species_id == "charizardmegay"
    assert e[to_id("Indeedee-Female")].species_id == "indeedeef"


def test_species_clause_evolution_line(pool, rules):
    e = pool[0]
    probs = check_roster([e[to_id("Mega Gengar")], e[to_id("Gengar")]], rules, check_size=False)
    assert any("species clause" in p for p in probs)
    probs = check_roster([e[to_id("Indeedee-Female")], e[to_id("Indeedee-Male")]], rules, check_size=False)
    assert any("species clause" in p for p in probs)


def test_budget(pool, rules):
    e = pool[0]
    expensive = sorted(e.values(), key=lambda x: -x.points)
    roster, seen = [], set()
    for x in expensive:
        if x.line not in seen:
            roster.append(x)
            seen.add(x.line)
        if len(roster) == 10:
            break
    assert any("over budget" in p for p in check_roster(roster, rules))


def test_item_clause_and_mega_stone(rules):
    a = PokemonSet("incineroar", item="Sitrus Berry", ability="Intimidate", moves=["Fake Out", "Flare Blitz"])
    b = PokemonSet("garchomp", item="Sitrus Berry", ability="Rough Skin", moves=["Earthquake"])
    assert any("item clause" in p for p in check_team([a, b], rules))
    m = PokemonSet("floettemega", item="Leftovers", ability="Flower Veil", moves=["Moonblast"])
    assert any("must hold" in p for p in check_set(m, rules))


def test_learnset_and_banned_combo(rules):
    s = PokemonSet("incineroar", item="Focus Sash", ability="Intimidate", moves=["Endeavor", "Moonblast"])
    probs = check_set(s, rules)
    assert any("cannot learn Moonblast" in p for p in probs)
    assert any("Sash + Endeavor" in p for p in probs)


def test_stats():
    lo, hi = wilson(50, 100)
    assert lo < 0.5 < hi and hi - lo < 0.2
    assert best_of(0.5, 5) == pytest.approx(0.5)
    assert best_of(0.6, 5) > 0.6
    # rock paper scissors -> uniform, value 0
    x, y, v = solve_matrix_game(np.array([[0, -1, 1], [1, 0, -1], [-1, 1, 0]]))
    assert np.allclose(x, 1 / 3, atol=1e-6) and abs(v) < 1e-6
    w = np.array([[0, 80], [20, 0]])
    s = bradley_terry(w)
    assert s[0] > s[1]


def test_dex_line_root():
    d = get_dex()
    assert d.line_root("floettemega") == "flabebe"
    assert d.line_root("slowbrogalar") in {"slowpokegalar", "slowpoke"}
