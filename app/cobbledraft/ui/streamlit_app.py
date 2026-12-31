"""Local web UI.  Run:  .venv\\Scripts\\streamlit run app\\cobbledraft\\ui\\streamlit_app.py"""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

import pandas as pd
import streamlit as st
import yaml

from cobbledraft.analysis.stats import best_of, wilson
from cobbledraft.data.dex import get_dex, to_id
from cobbledraft.data.legality import check_roster
from cobbledraft.data.pool import load_pool
from cobbledraft.data.rules import load_rules
from cobbledraft.data.sets import SetLibrary, export_team, import_paste
from cobbledraft.paths import ROOT, TOURNAMENTS_DIR
from cobbledraft.strategies.library import detect, load_library

st.set_page_config(page_title="Cobblemon Draft Lab", layout="wide")


@st.cache_resource
def load(tournament: str):
    rules = load_rules(tournament)
    entries, unmapped = load_pool(rules)
    return rules, entries, SetLibrary(rules, entries), unmapped


@st.cache_resource
def sim_client():
    from cobbledraft.sim.client import SimClient
    return SimClient()


tournaments = sorted(p.name for p in TOURNAMENTS_DIR.iterdir() if (p / "rules.yaml").exists())
tournament = st.sidebar.selectbox("Tournament", tournaments)
rules, entries, lib, unmapped = load(tournament)
by_name = {e.name: e for e in entries}
dex = get_dex()
PAGES = ["🏆 Team catalogue", "📋 Team plan", "⚔️ Play vs AI", "Pool & roster builder", "Draft assistant", "Opponent analysis",
         "Battle simulator", "🧪 AI audit", "Strategies", "Reports", "Rules"]
page = st.sidebar.radio("Page", PAGES, key="page")
st.sidebar.caption(f"{rules.name}\n\n{len(entries)} draftable · budget {rules.draft.budget} · "
                   f"roster {rules.draft.roster_min}-{rules.draft.roster_max} · bring {rules.battle.bring} pick {rules.battle.pick}")


def pool_df():
    rows = []
    for e in entries:
        s = dex.species[e.species_id]
        rows.append({"Pokémon": e.name, "Pts": e.points, "Types": "/".join(s["types"]),
                     "HP": s["baseStats"]["hp"], "Atk": s["baseStats"]["atk"], "Def": s["baseStats"]["def"],
                     "SpA": s["baseStats"]["spa"], "SpD": s["baseStats"]["spd"], "Spe": s["baseStats"]["spe"],
                     "Mega": e.is_mega, "Ladder usage %": round(100 * lib.viability(e.species_id), 1),
                     "Set source": lib.info(e.species_id).source.split(":")[0]})
    return pd.DataFrame(rows).sort_values(["Pts", "Ladder usage %"], ascending=False)


def _open_plan(team_id: str):
    st.session_state["team_id"] = team_id
    st.session_state["page"] = "📋 Team plan"


@st.cache_data(show_spinner=False)
def _catalogue():
    from cobbledraft.teams.catalogue import latest_catalogue
    return latest_catalogue()


def _pct(x, d=0):
    return "-" if x is None else f"{100 * x:.{d}f}%"


@st.cache_data(show_spinner="damage-calculating every draftable Pokémon against this roster...")
def _threats(names: tuple):
    from cobbledraft.optimise.evaluate import Evaluator
    from cobbledraft.teams import profile as P
    ev = Evaluator(rules, lib, sim_client())
    return P.threats(ev, [by_name[n] for n in names], entries, top=12)


@st.cache_data(show_spinner="simulating drafts from your seat...")
def _draft_plan(names: tuple, seat0: int, sims: int, use_state: bool, core: tuple):
    from cobbledraft.optimise.draft_assistant import load_state
    from cobbledraft.optimise.draftsim import quality_model
    from cobbledraft.teams import profile as P
    q = quality_model(entries, lib)
    r = [by_name[n] for n in names]
    taken = None
    if use_state:
        stt = load_state(rules, entries)
        taken = {k: v for k, v in stt.picks.items() if k != seat0 and v}
    imp = {e.species_id: 0.6 * (e.name in core) + 0.4 * q[e.species_id] for e in r}
    return P.draft_plan(rules, entries, q, r, imp, seat0, sims=sims, taken=taken, dex=dex, lib=lib)


def _team_picker(key: str, title: str, default_pos: int):
    """Team source for one side: catalogue team (pick 6, optionally edit the sets) or a pasted team."""
    from cobbledraft.data.legality import check_team
    st.subheader(title)
    cat = _catalogue()
    sources = (["Catalogue team"] if cat else []) + ["Paste a team"]
    src = st.radio("Team source", sources, key=f"{key}_src", horizontal=True)
    if src == "Catalogue team":
        tms = sorted([t for t in cat["teams"] if all(n in by_name for n in t["roster"])], key=lambda t: t["rank"])
        ids = [t["id"] for t in tms]
        tid = st.selectbox("Team", ids, index=min(default_pos, len(ids) - 1), key=f"{key}_tid",
                           format_func=lambda i: next(f"#{t['rank']} · {t['name']}" for t in tms if t["id"] == i))
        t = next(x for x in tms if x["id"] == tid)
        default6 = list(t["core"]) + [n for n in t["roster"] if n not in t["core"]][:rules.battle.bring - len(t["core"])]
        bring = st.multiselect(f"Bring ({rules.battle.bring})", t["roster"], default=default6,
                               max_selections=rules.battle.bring, key=f"{key}_bring_{tid}")
        paste = export_team(lib.team([by_name[n].species_id for n in bring])) if bring else ""
        if st.toggle("Edit the sets (moves, items, EVs, nature...)", key=f"{key}_edit_on"):
            paste = st.text_area("Sets", paste, height=430, key=f"{key}_edit_{tid}_{'-'.join(bring)}")
        else:
            st.caption(t.get("one_liner") or "")
    else:
        paste = st.text_area(f"Paste a Showdown / Cobblemon team ({rules.battle.pick}-{rules.battle.bring} Pokémon)",
                             height=430, key=f"{key}_paste")
    sets = import_paste(paste) if paste.strip() else []
    problems = []
    if sets:
        if not rules.battle.pick <= len(sets) <= rules.battle.bring:
            problems.append(f"needs {rules.battle.pick}-{rules.battle.bring} Pokémon (has {len(sets)})")
        problems += check_team(sets, rules, dex)
        names = [dex.species[s.species]["name"] if s.species in dex.species else s.species for s in sets]
        st.caption("Team: " + ", ".join(names))
    for pr in problems:
        st.warning(f"League rules: {pr}")
    ok = bool(sets) and rules.battle.pick <= len(sets)
    return paste, ok


def _readable(req: dict | None, choice: str, me_team: list[dict]) -> str:
    if not req:
        return choice
    if choice.startswith("team "):
        return "Bring: " + ", ".join(me_team[int(c) - 1]["species"] for c in choice[5:].strip() if c.isdigit())
    out = []
    for slot, part in zip(req.get("slots", []), choice.split(", ")):
        mega = part.endswith(" mega")
        base = part[:-5] if mega else part
        o = next((o for o in slot["options"] if o["value"] in (part, base)), None)
        if o is None or o["kind"] == "pass":
            continue
        if o["kind"] == "switch":
            out.append(f"{slot['mon'] or 'slot'} → switch to **{o['switchTo']}**")
        else:
            out.append(f"{slot['mon']}: {'Mega Evolve + ' if mega else ''}**{o['move']}**" + (f" → {o['target']}" if o.get("target") else ""))
    return " · ".join(out) or choice


def _submit(choice: str):
    B = st.session_state["battle"]
    try:
        v = sim_client().battle_choose(B["sid"], choice)
    except RuntimeError as e:
        st.session_state["battle_error"] = str(e)
        return
    if not v.get("ok", True) or v.get("error"):
        st.session_state["battle_error"] = v.get("error") or "invalid choice"
        return
    from cobbledraft.ui.battlelog import format_lines
    B["view"] = v
    B["rows"] += format_lines(v["log"])
    B["hint"] = None
    st.session_state.pop("battle_error", None)


if page == "⚔️ Play vs AI":
    from cobbledraft.optimise.roster import AGENTS
    from cobbledraft.ui.battlelog import format_lines, log_html
    from cobbledraft.ui.visuals import battle_board, preview_cards
    LEVELS = {"Pro (strongest, ~1-3 s per turn)": "pro", "Search": "search", "Lite search": "lite",
              "Greedy (easy)": "greedy", "Random (very easy)": "random"}
    B = st.session_state.get("battle")
    if B is None:
        st.title("Play against the AI")
        st.caption(f"{rules.battle.game_type.title()} · level {rules.battle.level} · bring "
                   f"{rules.battle.bring}, pick {rules.battle.pick} · max {rules.gimmicks.max_mega_per_battle} Mega. You control your "
                   f"team; the AI plays the other side with the same engine the simulations use.")
        c1, c2 = st.columns(2)
        with c1:
            my_paste, my_ok = _team_picker("me", "Your team", 0)
        with c2:
            ai_paste, ai_ok = _team_picker("ai", "Opponent (AI)", 1)
        s1, s2, s3 = st.columns([2, 1.3, 1])
        level = s1.selectbox("AI strength", list(LEVELS), index=0)
        open_sheet = s2.toggle("Open team sheets", value=True, help="Show the AI's items and abilities (VGC uses open team sheets)")
        s3.write("")
        if s3.button("Start battle ⚔️", type="primary", disabled=not (my_ok and ai_ok), width="stretch"):
            import random as _r
            agent = AGENTS[LEVELS[level]]
            v = sim_client().battle_start(rules.engine.format_id, my_paste, ai_paste, agent, seed=_r.randint(1, 10 ** 9))
            st.session_state["battle"] = {"sid": v["sid"], "view": v, "rows": format_lines(v["log"]), "agent": agent,
                                          "level": level, "teams": (my_paste, ai_paste), "open": open_sheet, "hint": None}
            st.rerun()
    else:
        v = B["view"]
        req = v.get("request")
        h1, h2, h3 = st.columns([3, 1, 1])
        h1.markdown(f"### Turn {v['turn']} · vs {B['level'].split(' (')[0]} AI")

        def _new():
            try:
                sim_client().battle_end(st.session_state["battle"]["sid"])
            except RuntimeError:
                pass
            st.session_state.pop("battle", None)
            st.session_state.pop("battle_error", None)

        def _rematch():
            import random as _r
            old = st.session_state["battle"]
            _new()
            nv = sim_client().battle_start(rules.engine.format_id, old["teams"][0], old["teams"][1], old["agent"], seed=_r.randint(1, 10 ** 9))
            st.session_state["battle"] = {**old, "sid": nv["sid"], "view": nv, "rows": format_lines(nv["log"]), "hint": None}

        h2.button("🔁 Rematch", on_click=_rematch, width="stretch")
        h3.button("✖ New battle", on_click=_new, width="stretch")
        if v.get("ended"):
            {"you": st.success, "ai": st.error}.get(v.get("winner"), st.info)(
                {"you": "🏆 You won!", "ai": "The AI won this one.", "tie": "Tie."}.get(v.get("winner"), "Battle over"))
        left, right = st.columns([3, 2])
        with left:
            st.iframe(battle_board(dex, v, B["open"]), height=330)
            if st.session_state.get("battle_error"):
                st.error(st.session_state["battle_error"])
            if req and req["kind"] == "preview":
                st.iframe(preview_cards(dex, v["foe"]["team"], "Their team") + preview_cards(dex, v["me"]["team"], "Your team"), height=300)
                mine = [f"{i + 1}. {m['species']}" for i, m in enumerate(v["me"]["team"])]
                chosen = st.multiselect(f"Choose your {req['pick']} - the first two you pick lead", mine, max_selections=req["pick"])
                if st.button("Confirm team", type="primary", disabled=len(chosen) != min(req["pick"], len(mine))):
                    _submit("team " + "".join(c.split(".")[0] for c in chosen))
                    st.rerun()
            elif req and req["kind"] == "switch":
                parts = []
                for sl in req["slots"]:
                    if not sl["must"]:
                        parts.append("pass")
                        continue
                    opts = sl["options"]
                    lab = {o["value"]: (f"{o['switchTo']} ({round(100 * o['hp'] / o['maxhp'])}%)" if o["kind"] == "switch" else "no switch")
                           for o in opts}
                    parts.append(st.selectbox(f"Replace {sl['mon'] or 'fainted Pokémon'} with", list(lab), format_func=lab.get,
                                              key=f"sw{v['turn']}_{sl['slot']}_{len(B['rows'])}"))
                if st.button("Send in", type="primary"):
                    _submit(", ".join(parts))
                    st.rerun()
            elif req and req["kind"] == "move":
                parts = []
                cols = st.columns(len(req["slots"]))
                for col, sl in zip(cols, req["slots"]):
                    with col:
                        base = [o for o in sl["options"] if not o.get("mega")]
                        if len(base) == 1 and base[0]["kind"] == "pass":
                            st.caption("(nothing to do)")
                            parts.append("pass")
                            continue

                        def label(o):
                            if o["kind"] == "switch":
                                return f"↪ Switch to {o['switchTo']} ({round(100 * o['hp'] / o['maxhp'])}%)"
                            cat = {"Physical": "phys", "Special": "spec", "Status": "status"}[o["category"]]
                            bp = f" {o['bp']}" if o["bp"] else ""
                            tgt = f" → {o['target']}" if o.get("target") else ""
                            prio = f" (+{o['priority']})" if o.get("priority", 0) > 0 else ""
                            return f"{o['move']}{prio} · {o['type']} {cat}{bp}{tgt} · PP {o['pp']}/{o['maxpp']}"
                        st.markdown(f"**{sl['mon']}**")
                        pick = st.radio("Action", [o["value"] for o in base], format_func=lambda val, b=base: label(next(o for o in b if o["value"] == val)),
                                        key=f"mv{v['turn']}_{sl['slot']}_{len(B['rows'])}", label_visibility="collapsed")
                        mega = False
                        if sl["canMega"]:
                            mega = st.checkbox("Mega Evolve", key=f"mega{v['turn']}_{sl['slot']}_{len(B['rows'])}")
                        parts.append(pick + (" mega" if mega and pick.startswith("move") else ""))
                b1, b2 = st.columns([1, 1])
                if b1.button("Confirm moves", type="primary", width="stretch"):
                    _submit(", ".join(parts))
                    st.rerun()
                if b2.button("💡 What would the pro AI do?", width="stretch"):
                    with st.spinner("thinking..."):
                        hres = sim_client().battle_hint(B["sid"], AGENTS["pro"])
                    B["hint"] = _readable(req, hres.get("hint") or "", v["me"]["team"])
                    st.rerun()
            if B.get("hint"):
                st.info(f"Pro AI suggests: {B['hint']}  (a mixed strategy: it does not always pick the same move)")
            elif req and req["kind"] in ("preview", "switch") and st.button("💡 Hint"):
                hres = sim_client().battle_hint(B["sid"], AGENTS["pro"])
                B["hint"] = _readable(req, hres.get("hint") or "", v["me"]["team"])
                st.rerun()
        with right:
            rows = B["rows"]
            last_turn = max((i for i, (k, _) in enumerate(rows) if k == "turn"), default=0)
            prev_turn = max((i for i, (k, _) in enumerate(rows[:last_turn]) if k == "turn"), default=0)
            st.markdown("**Last turn**")
            st.iframe(log_html(rows[prev_turn:] if last_turn else rows), height=260)
            with st.expander("Full battle log"):
                st.iframe(log_html(rows), height=500)

elif page == "🏆 Team catalogue":
    import math
    from cobbledraft.ui.visuals import gallery_cards
    cat = _catalogue()
    st.title("Choose your team")
    if not cat:
        st.info("No team catalogue yet. Run the big simulation once:  `cobbledraft teams`  (about 1-2 hours on 20 cores), "
                "then reload this page.")
        st.stop()
    teams = sorted(cat["teams"], key=lambda t: t["rank"])
    teams = [t for t in teams if all(n in by_name for n in t["roster"])]
    fin = cat["final"]
    st.caption(f"{cat['screen']['rosters']} candidate rosters screened ({cat['screen']['games']} games per pairing, fast AI); "
               f"the top {fin['rosters']} played a {fin['games']}-games-per-pairing round robin with the **{fin['agent']}** AI, "
               f"then {cat['field']['games']} games vs each of {cat['field']['opponents']} bot-drafted opponents. "
               f"Draftability = expected members you still get from seat {cat['seat']}. Built {cat['generated']}.")
    c1, c2, c3, c4 = st.columns([2, 1.2, 1.4, 1.4])
    styles = sorted({t.get("style") or "Balance" for t in teams})
    pick_styles = c1.multiselect("Battle style", styles, placeholder="all styles")
    only_final = c2.toggle("Finalists only", value=True)
    min_draft = c3.slider("Min. draftable members", 0.0, 12.0, 0.0, 0.5)
    sort_by = c4.selectbox("Sort by", ["Rank", "vs drafted field", "Draftability"])
    shown = [t for t in teams if (not pick_styles or (t.get("style") or "Balance") in pick_styles)
             and (t.get("finalist") or not only_final) and (t.get("draft_expected") or 0) >= min_draft]
    if sort_by == "vs drafted field":
        shown.sort(key=lambda t: -(t.get("field_win") or 0))
    elif sort_by == "Draftability":
        shown.sort(key=lambda t: -(t.get("draft_expected") or 0))
    if not shown:
        st.warning("No team matches the filters.")
        st.stop()
    labels = {t["id"]: f"#{t['rank']} · {t['name']} ({t.get('style')})" for t in shown}
    s1, s2 = st.columns([3, 1])
    sel = s1.selectbox("Team", list(labels), format_func=labels.get,
                       index=list(labels).index(st.session_state["team_id"]) if st.session_state.get("team_id") in labels else 0)
    s2.write("")
    s2.button("Open team plan →", type="primary", on_click=_open_plan, args=(sel,), width="stretch")
    st.iframe(gallery_cards(dex, shown, by_name, selected=sel), height=268 * math.ceil(len(shown) / 2) + 30)

elif page == "📋 Team plan":
    import math
    from cobbledraft.optimise.compositions import Composition
    from cobbledraft.optimise.draftsim import quality_model
    from cobbledraft.strategies.library import detect as _detect
    from cobbledraft.teams import profile as P
    from cobbledraft.ui.visuals import (composition_cards, draft_plan_html, roster_cards, speed_tiers, type_heatmap)
    cat = _catalogue()
    if not cat:
        st.info("No team catalogue yet - run `cobbledraft teams`, or use the roster builder.")
        st.stop()
    teams = sorted([t for t in cat["teams"] if all(n in by_name for n in t["roster"])], key=lambda t: t["rank"])
    ids = [t["id"] for t in teams]
    cur = st.session_state.get("team_id") if st.session_state.get("team_id") in ids else ids[0]
    tid = st.selectbox("Team", ids, index=ids.index(cur), format_func=lambda i: next(f"#{t['rank']} · {t['name']}" for t in teams if t["id"] == i))
    st.session_state["team_id"] = tid
    t = next(x for x in teams if x["id"] == tid)
    roster = [by_name[n] for n in t["roster"]]
    sets = lib.team([e.species_id for e in roster])
    base_sets = [lib.info(e.species_id).base for e in roster]
    core = [by_name[n] for n in t["core"]]
    leads = [by_name[n] for n in t["leads"]]
    st.title(t["name"])
    st.markdown(f"**{t.get('style')}** · {t['points']} pts · {len(roster)} Pokémon · {', '.join(t.get('archetypes') or [])}")
    st.info(t.get("one_liner") or "")
    m = st.columns(5)
    m[0].metric("Rank", f"#{t['rank']}" + ("" if t.get("finalist") else " (screened)"))
    m[1].metric("Elo", f"{(t.get('elo') or t.get('screen_elo') or 0):.0f}")
    m[2].metric("Game win vs top teams", _pct(t.get("win")),
                help=None if t.get("win_ci") is None else f"95% CI {_pct(t['win_ci'][0])} – {_pct(t['win_ci'][1])}, {t['games']} games")
    m[3].metric("vs bot-drafted field", _pct(t.get("field_win")),
                help=None if t.get("field_ci") is None else f"95% CI {_pct(t['field_ci'][0])} – {_pct(t['field_ci'][1])}; "
                f"mean Bo5 {_pct(t.get('field_bo5'))}")
    m[4].metric(f"Draftable (seat {t.get('seat')})", f"{(t.get('draft_expected') or 0):.1f}/{len(roster)}",
                help=f"P(all of them) {_pct(t.get('draft_all'))}")
    if st.button("Use as my roster (my_roster.yaml)"):
        (rules.folder / "my_roster.yaml").write_text(yaml.safe_dump(t["roster"], allow_unicode=True), encoding="utf-8")
        st.success("saved - the opponent analysis and roster builder now start from this team")

    tabs = st.tabs(["Team sheet", "Game plan", "Abilities & roles", "Weaknesses & speed", "Threats & watch-outs",
                    "Draft plan", "Simulation evidence"])
    with tabs[0]:
        st.caption("Sets from high-rated ladder usage; items resolved so none repeats (item clause). Purple border = Mega. "
                   "Hover a move for its effect.")
        st.iframe(roster_cards(dex, roster, sets), height=290 * math.ceil(len(roster) / 4) + 20)
        with st.expander("Paste for Showdown / Cobblemon"):
            st.code(export_team(sets), language=None)

    with tabs[1]:
        st.subheader("Best 4 to play")
        comps = []
        for c in t.get("comps") or []:
            comp = Composition([by_name[n] for n in c["members"]], c["score"], [by_name[n] for n in c["leads"]],
                               c.get("archetypes") or [], c.get("roles") or [], c.get("sim_win"),
                               tuple(c["sim_ci"]) if c.get("sim_ci") else None, c.get("games") or 0)
            comps.append(comp)
        if comps:
            st.caption("Highlighted = leads. Win % = simulated games of exactly these 4 against the other top teams.")
            st.iframe(composition_cards(dex, comps, max(c.score for c in comps)), height=180 * len(comps) + 20)
        st.subheader("Turn 1")
        back = [e for e in core if e not in leads]
        for line in P.turn_one(dex, lib, leads, back):
            st.markdown(f"- {line}")
        st.subheader("How the plan works")
        for a in _detect([lib.info(e.species_id).base for e in core]):
            with st.expander(f"{a['name']} — {', '.join(dex.species[m]['name'] if m in dex.species else m for m in a['members'])}", expanded=True):
                st.markdown(f"**Plan:** {a['plan']}\n\n**Needs:** {a['payoff']}\n\n**Beaten by:** {', '.join(a['counters'])}")
        bench = [e for e in roster if e not in core]
        st.subheader("Bench: when to bring them")
        for e, s0 in zip(roster, base_sets):
            if e in bench:
                st.markdown(f"- **{e.name}** — {', '.join(P.roles_of(dex, e, s0))}")

    with tabs[2]:
        rows = []
        for e, s0, s1 in zip(roster, base_sets, sets):
            ab_id = P.ability_of(dex, e, s0)
            ab = dex.abilities.get(ab_id, {})
            rows.append({"Pokémon": e.name, "Ability": ab.get("name", ab_id), "What it does": ab.get("shortDesc", ""),
                         "Item": dex.items.get(to_id(s1.item), {}).get("name", s1.item), "Roles": ", ".join(P.roles_of(dex, e, s0)),
                         "Speed (lv50)": P.speed_of(dex, e, s0), "Moves": ", ".join(s0.moves)})
        st.dataframe(pd.DataFrame(rows), hide_index=True, width="stretch")
        roles_count = pd.Series([r for e, s0 in zip(roster, base_sets) for r in P.roles_of(dex, e, s0)]).value_counts()
        st.caption("Role coverage: " + " · ".join(f"{k} ×{v}" for k, v in roles_count.items()))

    with tabs[3]:
        chart = P.type_chart(dex, roster, base_sets)
        st.subheader("Type chart (damage taken)")
        st.caption("Red = weak, green = resists, grey = immune (abilities like Levitate / Flash Fire included; Megas shown in "
                   "their Mega form). Bottom row: how many are weak / resist-or-immune.")
        st.iframe(type_heatmap(dex, roster, chart), height=34 * len(roster) + 150)
        holes = sorted(chart, key=lambda r: -r.net)[:3]
        st.markdown("**Most dangerous attacking types:** " + ", ".join(f"{r.type} ({r.weak} weak, {r.resist + r.immune} resist)" for r in holes))
        gaps = P.coverage_gaps(dex, base_sets)
        st.markdown("**Types nobody hits super-effectively:** " + (", ".join(gaps) if gaps else "none - full coverage"))
        st.subheader("Speed tiers")
        mode = st.radio("View", ["normal", "tailwind", "trickroom"], horizontal=True,
                        format_func={"normal": "Normal", "tailwind": "Under our Tailwind", "trickroom": "Under Trick Room"}.get)
        th = _threats(tuple(t["roster"]))
        rows = [(e.name, P.speed_of(dex, e, s0), True) for e, s0 in zip(roster, base_sets)]
        rows += [(f"{x.entry.name} (threat)", x.speed, False) for x in th[:6]]
        st.iframe(speed_tiers(rows, mode), height=22 * len(rows) + 30)

    with tabs[4]:
        th = _threats(tuple(t["roster"]))
        st.subheader("Watch out for")
        from cobbledraft.strategies.library import detect as _det
        for tip in P.watch_outs(dex, lib, rules, roster, base_sets, _det(base_sets), P.type_chart(dex, roster, base_sets), th, entries):
            st.markdown(f"- {tip}")
        st.subheader("Biggest threats in the pool")
        st.caption("Every draftable Pokémon you do not own, damage-calculated against your roster with its usual set: how hard "
                   "it hits you, how many of yours it outspeeds, and your best answer.")
        st.dataframe(pd.DataFrame([{
            "Threat": x.entry.name, "Pts": x.entry.points, "Speed": x.speed, "Outspeeds": f"{x.outspeeds}/{len(roster)}",
            "Hits hardest": ", ".join(f"{n} {100 * f:.0f}% ({mv})" for n, f, mv in x.hits[:3]),
            "Your best answer": f"{x.answer[0]}: {x.answer[2]} {100 * x.answer[1]:.0f}%"} for x in th]),
            hide_index=True, width="stretch")

    with tabs[5]:
        st.caption("Simulated snake drafts: the other seats are bots that value ladder usage against price (with noise). "
                   "For each pick you get, the plan takes the member you would most likely lose by waiting.")
        d1, d2, d3 = st.columns(3)
        seat = d1.number_input("Your seat (round-1 position)", 1, rules.draft.players, int(t.get("seat") or 1))
        sims = d2.slider("Simulated drafts", 50, 600, 200, step=50)
        use_state = d3.toggle("Use picks already in draft_state.yaml", value=False)
        plan, avail = _draft_plan(tuple(t["roster"]), int(seat) - 1, sims, use_state, tuple(t["core"]))
        exp, p_all = P.draftability(plan)
        k1, k2 = st.columns(2)
        k1.metric("Expected members you get", f"{exp:.1f}/{len(roster)}")
        k2.metric("Chance to get all of them", _pct(p_all, 1))
        st.iframe(draft_plan_html(dex, plan), height=62 * len(plan) + 50)

    with tabs[6]:
        st.subheader("Round robin vs the other top teams")
        if t.get("vs"):
            names = {x["id"]: x["name"] for x in cat["teams"]}
            df = pd.DataFrame([{"Opponent": names.get(k, k), "Game win %": round(100 * v, 1),
                                f"Bo{rules.battle.best_of} win %": round(100 * best_of(v, rules.battle.best_of), 1)}
                               for k, v in sorted(t["vs"].items(), key=lambda kv: -kv[1])])
            st.dataframe(df, hide_index=True, width="stretch")
            st.caption(f"{cat['final']['games']} games per pairing with the {cat['final']['agent']} AI; "
                       f"overall {_pct(t.get('win'))} ({_pct((t.get('win_ci') or [0, 0])[0])}–{_pct((t.get('win_ci') or [0, 0])[1])}).")
        else:
            st.write("Screened out before the final round robin (fast-AI Elo only).")
        if t.get("field_win") is not None:
            st.subheader("Against rosters drafted around it")
            st.write(f"{_pct(t['field_win'])} game win (95% CI {_pct(t['field_ci'][0])}–{_pct(t['field_ci'][1])}, "
                     f"{t['field_games']} games), mean Bo5 {_pct(t.get('field_bo5'))}. Opponents come from simulated exclusive "
                     f"drafts in which this roster is already taken.")
        st.caption(f"Source: {t['source']}. How good is the AI that played these games? See the 🧪 AI audit page.")

elif page == "🧪 AI audit":
    st.title("How good is the battle AI?")
    files = sorted((ROOT / "reports").glob("*_ai_audit.md"), reverse=True)
    if not files:
        st.info("Run `cobbledraft audit-ai` first.")
    else:
        st.markdown(files[0].read_text(encoding="utf-8"))

elif page == "Pool & roster builder":
    st.title("Draft pool")
    if unmapped:
        st.warning(f"CSV names not mapped to engine species: {unmapped}")
    df = pool_df()
    q = st.text_input("Filter")
    if q:
        df = df[df["Pokémon"].str.contains(q, case=False) | df["Types"].str.contains(q, case=False)]
    st.dataframe(df, width='stretch', height=380, hide_index=True)

    st.header("Roster builder")
    from cobbledraft.reports.library import strong_rosters
    saved = [r for r in strong_rosters() if all(n in by_name for n in r.names)]
    my_file = rules.folder / "my_roster.yaml"
    mine_saved = [n for n in (yaml.safe_load(my_file.read_text(encoding="utf-8")) or [])] if my_file.exists() else []
    sources = {"My roster (my_roster.yaml)": [n for n in mine_saved if n in by_name]}
    for r in saved:
        label = r.name + (f" · Elo {r.elo:.0f}" if r.elo else "") + (" · 🏆 champion" if r.note == "champion" else "")
        sources[label] = r.names
    choice = st.selectbox("Load a roster (your own, or a strong roster from the optimiser / self-play runs)",
                          list(sources), key="roster_source")
    if st.session_state.get("_loaded_source") != choice:
        st.session_state["_loaded_source"] = choice
        st.session_state["roster_picks"] = sources[choice]
    picks = st.multiselect("Roster", sorted(by_name), key="roster_picks")
    roster = [by_name[n] for n in picks]
    pts = sum(e.points for e in roster)
    c1, c2, c3 = st.columns(3)
    c1.metric("Points", f"{pts}/{rules.draft.budget}")
    c2.metric("Size", f"{len(roster)}/{rules.draft.roster_min}-{rules.draft.roster_max}")
    probs = check_roster(roster, rules)
    c3.metric("Legal", "yes" if not probs else "no")
    for p in probs:
        st.error(p)
    if st.button("Save as my roster (my_roster.yaml)"):
        my_file.write_text(yaml.safe_dump(picks, allow_unicode=True), encoding="utf-8")
        st.success("saved")
    if roster:
        import math
        from cobbledraft.ui.visuals import composition_cards, roster_cards
        sets = lib.team([e.species_id for e in roster])
        st.subheader("Team sheet")
        st.caption("Sets from ladder usage (Champions VGC 1760+); items resolved so no item repeats (item clause). "
                   "Mega cards have a purple border. Hover a move for its effect.")
        st.iframe(roster_cards(dex, roster, sets), height=290 * math.ceil(len(roster) / 4) + 20)

        st.subheader("Best 4-Pokémon teams inside this roster")
        st.caption("Every 4-of-roster combination (max 1 Mega) is scored vs a field of strong rosters: damage/speed "
                   "matrix (coverage, bulk, speed), ladder quality and synergy (speed control, Fake Out, redirection, "
                   "Intimidate). Highlighted = suggested leads. Confirm the top ones with real simulations below.")
        cc1, cc2, cc3 = st.columns(3)
        size = cc1.radio("Team size", [4, 6], horizontal=True, help="4 = the 4 you play; 6 = the 6 you bring")
        top_n = cc2.slider("Show top", 3, 15, 6)
        n_field = cc3.slider("Opponent rosters in the field", 2, 8, 5)

        @st.cache_data(show_spinner="scoring combinations...")
        def comps_cached(names: tuple, size: int, top_n: int, field_keys: tuple):
            from cobbledraft.optimise.compositions import compositions
            from cobbledraft.optimise.evaluate import Evaluator
            ev = Evaluator(rules, lib, sim_client())
            fld = [(f"field{i}", [by_name[n] for n in k]) for i, k in enumerate(field_keys)]
            return compositions(ev, [by_name[n] for n in names], fld, size=size, top=top_n)

        from cobbledraft.optimise.draftsim import quality_model
        from cobbledraft.optimise.league import meta_rosters
        field_rosters = [r.names for r in saved if set(r.names) != set(picks)]
        field_rosters += [[e.name for e in r] for r in meta_rosters(entries, rules, quality_model(entries, lib))]
        uniq = []
        for f in field_rosters:
            if set(f) != set(picks) and all(set(f) != set(u) for u in uniq):
                uniq.append(f)
        field_keys = tuple(tuple(f) for f in uniq[:n_field])
        comps = comps_cached(tuple(picks), size, top_n, field_keys)
        sim_key = ("sims", tuple(picks), size, field_keys)
        if sim_key in st.session_state:
            comps = st.session_state[sim_key]
        if comps:
            st.iframe(composition_cards(dex, comps, comps[0].score), height=min(1600, 175 * len(comps) + 20))
            sc1, sc2 = st.columns([1, 2])
            n_sim = sc1.number_input("Simulate the top", 1, len(comps), min(3, len(comps)))
            g_sim = sc2.slider("Games per opponent roster", 10, 60, 20, step=10)
            if st.button("Confirm by simulation (lite search AI)", type="primary"):
                from cobbledraft.optimise.compositions import simulate
                from cobbledraft.optimise.evaluate import Evaluator
                ev = Evaluator(rules, lib, sim_client())
                fld = [(f"field {i + 1}", [by_name[n] for n in k]) for i, k in enumerate(field_keys)]
                prog = st.progress(0.0, "simulating...")
                for i, c in enumerate(comps[:n_sim]):
                    simulate(ev, roster, c, fld, games=g_sim)
                    prog.progress((i + 1) / n_sim, f"{i + 1}/{n_sim} teams simulated")
                ranked = sorted(comps[:n_sim], key=lambda c: -(c.sim_win or 0)) + comps[n_sim:]
                st.session_state[sim_key] = ranked
                st.rerun()
        with st.expander("Field used for scoring"):
            for i, k in enumerate(field_keys, 1):
                st.write(f"field {i}: {', '.join(k)}")

        st.subheader("Strategies this roster supports")
        for a in detect(sets):
            st.markdown(f"- **{a['name']}** — {', '.join(a['members'])}")
        with st.expander("Sets (paste into Showdown / Cobblemon)"):
            st.code(export_team(sets), language=None)

elif page == "Draft assistant":
    from cobbledraft.optimise.draft_assistant import DraftState, recommend, whose_turn
    st.title("Live draft assistant")
    st.caption("Monte Carlo over the rest of the snake draft: each candidate pick is followed by simulated drafts; "
               "our final roster is scored against the other seats' rosters (damage/speed matrix + ladder quality).")
    path = rules.folder / "draft_state.yaml"
    data = yaml.safe_load(path.read_text(encoding="utf-8")) if path.exists() else {}
    data = data or {}
    n = rules.draft.players
    my_seat = st.number_input("My seat (round-1 position)", 1, n, int(data.get("my_seat", 1)))
    picks_in = data.get("picks") or {}
    taken_all = []
    picks = {}
    cols = st.columns(3)
    for i in range(1, n + 1):
        with cols[(i - 1) % 3]:
            cur = [x for x in (picks_in.get(i) or []) if x in by_name]
            options = sorted(set(by_name) - set(taken_all) | set(cur))
            picks[i] = st.multiselect(f"Seat {i}{' (me)' if i == my_seat else ''}", options, default=cur, key=f"seat{i}")
            taken_all += picks[i]
    if st.button("Save draft state"):
        path.write_text(yaml.safe_dump({"my_seat": int(my_seat), "picks": picks}, allow_unicode=True), encoding="utf-8")
        st.success("saved")
    mine = [by_name[x] for x in picks[my_seat]]
    st.write(f"My roster: {', '.join(x.name for x in mine) or '-'} — {sum(e.points for e in mine)}/{rules.draft.budget} pts")
    c1, c2 = st.columns(2)
    nc = c1.slider("Candidates to evaluate", 5, 30, 12)
    ro = c2.slider("Rollouts per candidate", 2, 20, 6)
    if st.button("Recommend next pick", type="primary"):
        from cobbledraft.optimise.evaluate import Evaluator
        from cobbledraft.optimise.roster import RosterOptimiser
        state = DraftState(my_seat=int(my_seat) - 1,
                           picks={i - 1: [by_name[x] for x in picks[i]] for i in range(1, n + 1)})
        ev = Evaluator(rules, lib, sim_client())
        opt = RosterOptimiser(rules, entries, ev, log=lambda m: None)
        prog = st.progress(0.0)
        msgs = []
        recs = recommend(opt, state, n_candidates=nc, rollouts=ro,
                         log=lambda m: (msgs.append(m), prog.progress(min(1.0, len(msgs) / nc))))
        st.dataframe(pd.DataFrame([{"Pokémon": r.entry.name, "Pts": r.entry.points, "Score": round(r.mean, 3),
                                    "± sd": round(r.sd, 3), "Ladder usage %": round(100 * lib.viability(r.entry.species_id), 1)}
                                   for r in recs]), hide_index=True, width='stretch')
        st.success(f"Pick **{recs[0].entry.name}** — if taken: {', '.join(r.entry.name for r in recs[1:4])}")
        st.write("Likely final roster:", ", ".join(e.name for e in recs[0].example_roster))

elif page == "Opponent analysis":
    from cobbledraft.optimise.evaluate import Evaluator
    from cobbledraft.optimise.opponent import analyse, report, sets_to_pool
    st.title("Opponent analysis")
    st.caption("Team preview is solved as a game: our top bring-6 options x their top bring-6 options, every pairing "
               "simulated, then a Nash equilibrium over the payoff matrix. The chosen bring is re-checked with the strong agent.")
    default = []
    my_file = rules.folder / "my_roster.yaml"
    if my_file.exists():
        default = [n for n in yaml.safe_load(my_file.read_text(encoding="utf-8")) or [] if n in by_name]
    mine_names = st.multiselect("Our roster", sorted(by_name), default=default)
    mode = st.radio("Opponent input", ["Pick from pool", "Paste Showdown/Cobblemon sets"], horizontal=True)
    opp_sets = None
    if mode == "Pick from pool":
        theirs = [by_name[x] for x in st.multiselect("Their roster", sorted(by_name))]
    else:
        text = st.text_area("Paste their team", height=250)
        theirs, opp_sets, unknown = sets_to_pool(import_paste(text), entries) if text.strip() else ([], None, [])
        if unknown:
            st.warning(f"not in pool: {unknown}")
        st.write(", ".join(e.name for e in theirs))
    c1, c2 = st.columns(2)
    games = c1.slider("Games per bring pairing", 10, 100, 30, step=10)
    deep = c2.slider("Games for the deep check", 20, 200, 60, step=20)
    name = st.text_input("Opponent name", "opponent")
    if st.button("Analyse", type="primary", disabled=not (mine_names and theirs)):
        mine = [by_name[x] for x in mine_names]
        ev = Evaluator(rules, lib, sim_client())
        status = st.status("simulating...", expanded=True)
        a = analyse(ev, mine, theirs, opp_sets=opp_sets, games=games, deep_games=deep, log=lambda m: status.write(m))
        status.update(label="done", state="complete")
        md = report(a, mine, theirs, rules, lib, f"Match plan vs {name}")
        from cobbledraft.reports.report import save
        save(f"vs_{to_id(name)}", md)
        st.markdown(md, unsafe_allow_html=True)
        if a.deep and a.deep[0].sim and a.deep[0].sim.logs:
            with st.expander("Sample battle log (paste into a Showdown replay viewer)"):
                st.code(a.deep[0].sim.logs[0], language=None)

elif page == "Battle simulator":
    st.title("Battle simulator")
    c1, c2 = st.columns(2)
    ta = c1.text_area("Team A (paste)", height=300)
    tb = c2.text_area("Team B (paste)", height=300)
    from cobbledraft.optimise.roster import AGENTS
    agents = {"pro search (strongest, slow)": AGENTS["pro"], "search": AGENTS["search"], "lite search": AGENTS["lite"],
              "greedy (fast)": "greedy", "random": "random"}
    ag = st.selectbox("AI for both sides", list(agents), index=1)
    g = st.slider("Games", 10, 500, 100, step=10)
    if st.button("Simulate", type="primary", disabled=not (ta.strip() and tb.strip())):
        r = sim_client().run(rules.engine.format_id, ta, tb, games=g, agent_a=agents[ag], agent_b=agents[ag], keep_logs=1)
        lo, hi = wilson(r.wins_a + 0.5 * r.ties, r.games)
        st.metric("Team A game win rate", f"{r.score_a:.1%}", help=f"95% CI {lo:.1%} - {hi:.1%}")
        st.write(f"95% CI {lo:.1%} – {hi:.1%} · Bo{rules.battle.best_of}: {best_of(r.score_a, rules.battle.best_of):.1%} · "
                 f"avg {r.avg_turns:.1f} turns · ties {r.ties}")
        if r.errors:
            st.warning(r.errors[:3])
        if r.logs:
            with st.expander("Battle log"):
                st.code(r.logs[0], language=None)

elif page == "Strategies":
    st.title("Strategy library")
    st.caption(f"Edit {Path('app/cobbledraft/strategies/library.yaml')} to add or change archetypes.")
    for a in load_library():
        with st.expander(a["name"]):
            st.markdown(f"**Plan:** {a['plan']}\n\n**Payoff:** {a['payoff']}\n\n**Counters:** {', '.join(a['counters'])}")
            members = [e.name for e in entries if detect([lib.info(e.species_id).base], [a])]
            st.write("Pool members that enable it:", ", ".join(members) or "-")

elif page == "Reports":
    st.title("Reports")
    files = sorted((ROOT / "reports").glob("*.md"), reverse=True)
    if not files:
        st.info("No reports yet - run `cobbledraft optimise` or an opponent analysis.")
    else:
        f = st.selectbox("Report", files, format_func=lambda p: p.name)
        st.markdown(f.read_text(encoding="utf-8"), unsafe_allow_html=True)

elif page == "Rules":
    st.title("Rules")
    st.code((rules.folder / "rules.yaml").read_text(encoding="utf-8"), language="yaml")
    st.write("Engine format:", rules.engine.format_id)
