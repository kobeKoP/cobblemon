import pytest

from cobbledraft.data.dex import to_id
from cobbledraft.data.legality import check_roster, check_team
from cobbledraft.data.pool import load_pool
from cobbledraft.data.rules import load_rules
from cobbledraft.data.sets import SetLibrary, assign_items, clamp_evs, export_team, import_paste, sp_to_evs
from cobbledraft.optimise.draft_assistant import DraftState, whose_turn
from cobbledraft.optimise.draftsim import quality_model, simulate_draft, snake_order
from cobbledraft.strategies.library import detect, load_library


@pytest.fixture(scope="module")
def env():
    rules = load_rules("season4")
    entries, _ = load_pool(rules)
    return rules, entries, SetLibrary(rules, entries)


def test_every_pool_set_is_legal(env):
    rules, entries, lib = env
    bad = {e.name: lib.problems(lib.info(e.species_id).base) for e in entries}
    assert {k: v for k, v in bad.items() if v} == {}


def test_team_item_clause_resolved(env):
    rules, entries, lib = env
    ids = ["incineroar", "farigiraf", "rillaboom", "kingambit", "sneasler", "floettemega"]
    sets = lib.team(ids)
    items = [to_id(s.item) for s in sets]
    assert len(set(items)) == len(items)
    assert sets[-1].item == "floettite"
    assert check_team(sets, rules) == []


def test_paste_roundtrip(env):
    rules, entries, lib = env
    sets = lib.team(["incineroar", "floettemega"])
    back = import_paste(export_team(sets))
    assert back[0].species == "incineroar" and back[1].species == "floetteeternal"
    assert [to_id(m) for m in back[0].moves] == [to_id(m) for m in sets[0].moves]


def test_spread_conversion():
    assert sp_to_evs([32, 0, 0, 32, 0, 2]) == {"hp": 252, "spa": 252, "spe": 4}
    assert sum(clamp_evs({"hp": 252, "def": 252, "spd": 12}).values()) <= 510


def test_assign_items_unique(env):
    rules, entries, lib = env
    prefs = {"a": [("sitrusberry", 0.9)], "b": [("sitrusberry", 0.6), ("leftovers", 0.3)]}
    out = assign_items(prefs, lib.dex)
    assert out == {"a": "sitrusberry", "b": "leftovers"}


def test_simulated_draft_rosters_are_legal_and_exclusive(env):
    rules, entries, lib = env
    q = quality_model(entries, lib)
    rosters = simulate_draft(entries, rules, q, seed=3)
    assert len(rosters) == rules.draft.players
    seen = set()
    for r in rosters:
        assert check_roster(r, rules) == []
        ids = {e.species_id for e in r}
        assert not (ids & seen)
        seen |= ids


def test_snake_order_and_turn(env):
    rules, entries, lib = env
    assert snake_order(3, 2) == [0, 1, 2, 2, 1, 0]
    by = {to_id(e.name): e for e in entries}
    picks = {i: [] for i in range(6)}
    picks[0] = [by["sneasler"]]
    assert whose_turn(DraftState(my_seat=2, picks=picks), rules) == 1


def test_strategy_detection(env):
    rules, entries, lib = env
    sets = lib.team(["whimsicott", "farigiraf", "incineroar"])
    ids = {a["id"] for a in detect(sets, load_library())}
    assert {"tailwind", "trickroom"} <= ids
