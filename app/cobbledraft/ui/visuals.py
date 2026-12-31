"""HTML cards for Pokémon sets and team compositions (rendered with st.components.v1.html)."""
from __future__ import annotations

import html

from ..data.dex import Dex, to_id
from ..data.legality import PokemonSet
from ..data.pool import PoolEntry

SPRITES = "https://play.pokemonshowdown.com/sprites"
TYPE_COLORS = {
    "Normal": "#9FA19F", "Fire": "#E62829", "Water": "#2980EF", "Electric": "#FAC000", "Grass": "#3FA129",
    "Ice": "#3DCEF3", "Fighting": "#FF8000", "Poison": "#9141CB", "Ground": "#915121", "Flying": "#81B9EF",
    "Psychic": "#EF4179", "Bug": "#91A119", "Rock": "#AFA981", "Ghost": "#704170", "Dragon": "#5060E1",
    "Dark": "#624D4E", "Steel": "#60A1B8", "Fairy": "#EF70EF", "Stellar": "#40B5A5",
}
STAT_LABEL = {"hp": "HP", "atk": "Atk", "def": "Def", "spa": "SpA", "spd": "SpD", "spe": "Spe"}

CSS = """
<style>
body{margin:0;font-family:'Segoe UI',system-ui,sans-serif;background:transparent;color:#1d2433}
.grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(250px,1fr));gap:12px}
.card{background:#fff;border:1px solid #e3e7ef;border-radius:14px;padding:10px 12px;box-shadow:0 1px 3px rgba(20,30,60,.06)}
.card.mega{border-color:#c9a3ff;box-shadow:0 0 0 2px #efe3ff}
.head{display:flex;align-items:center;gap:8px}
.head img.mon{width:72px;height:72px;object-fit:contain;image-rendering:auto}
.name{font-weight:700;font-size:15px;line-height:1.15}
.pts{font-size:11px;color:#6b7385}
.type{display:inline-block;color:#fff;font-size:10px;font-weight:700;padding:1px 7px;border-radius:9px;margin:2px 3px 0 0;text-transform:uppercase;letter-spacing:.3px}
.row{font-size:12px;margin-top:5px;display:flex;align-items:center;gap:5px}
.row img{width:24px;height:24px}
.lbl{color:#6b7385;font-size:11px;min-width:44px}
.moves{display:grid;grid-template-columns:1fr 1fr;gap:4px;margin-top:7px}
.move{font-size:11.5px;color:#fff;border-radius:7px;padding:3px 6px;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.move small{opacity:.85;font-size:9.5px}
.stats{font-size:10.5px;color:#4a5263;margin-top:5px}
.comp{background:#fff;border:1px solid #e3e7ef;border-radius:14px;padding:10px 12px;margin-bottom:10px}
.comp .top{display:flex;justify-content:space-between;align-items:center}
.comp .rank{font-weight:800;font-size:18px;color:#5060E1;margin-right:8px}
.comp .mons{display:flex;gap:6px;align-items:flex-end;margin:6px 0}
.comp .slot{text-align:center;font-size:11px;width:84px}
.comp .slot img{width:64px;height:64px;object-fit:contain}
.comp .slot.lead{background:#eef3ff;border-radius:10px}
.tag{display:inline-block;background:#f1f3f8;border-radius:8px;padding:1px 7px;font-size:11px;margin:2px 3px 0 0}
.tag.arch{background:#efe3ff}
.score{font-size:12px;color:#4a5263;text-align:right}
.bar{height:6px;background:#eef0f5;border-radius:4px;overflow:hidden;margin-top:3px;width:160px}
.bar div{height:100%;background:linear-gradient(90deg,#5060E1,#3FA129)}
</style>
"""


def sprite_id(dex: Dex, sid: str) -> tuple[str, str]:
    s = dex.species[sid]
    base = to_id(s["baseSpecies"])
    forme = to_id(s["forme"]) if s["forme"] else ""
    return (f"{base}-{forme}" if forme else base), base


def sprite_img(dex: Dex, sid: str, cls: str = "mon") -> str:
    full, base = sprite_id(dex, sid)
    chain = [f"{SPRITES}/home-centered/{full}.png", f"{SPRITES}/dex/{full}.png", f"{SPRITES}/gen5/{full}.png",
             f"{SPRITES}/home-centered/{base}.png"]
    # onerror walks the fallback chain (new megas are missing from some sprite sets)
    js = ("var c=this.dataset.c.split('|');if(c.length){this.src=c.shift();this.dataset.c=c.join('|')}"
          "else{this.onerror=null}")
    return f'<img class="{cls}" src="{chain[0]}" data-c="{"|".join(chain[1:])}" onerror="{js}" loading="lazy">'


def item_img(name: str) -> str:
    slug = name.lower().replace(" ", "-").replace("'", "")
    return f'<img src="{SPRITES}/itemicons/{slug}.png" onerror="this.style.display=\'none\'">'


def type_badges(types: list[str]) -> str:
    return "".join(f'<span class="type" style="background:{TYPE_COLORS.get(t, "#888")}">{t}</span>' for t in types)


def set_card(dex: Dex, entry: PoolEntry, s: PokemonSet, extra: str = "") -> str:
    sp = dex.species[entry.species_id]
    item = dex.items.get(to_id(s.item), {}).get("name", s.item)
    ability = sp["abilities"]["0"] if entry.is_mega else dex.abilities.get(to_id(s.ability), {}).get("name", s.ability)
    moves = []
    for m in s.moves:
        mv = dex.moves.get(to_id(m))
        if not mv:
            continue
        cat = {"Physical": "Phys", "Special": "Spec", "Status": "Status"}[mv["category"]]
        bp = f" {mv['basePower']}" if mv["basePower"] else ""
        moves.append(f'<div class="move" style="background:{TYPE_COLORS.get(mv["type"], "#888")}" '
                     f'title="{html.escape(mv.get("shortDesc") or "")}">{html.escape(mv["name"])} <small>{cat}{bp}</small></div>')
    evs = " / ".join(f"{v} {STAT_LABEL[k]}" for k, v in s.evs.items() if v)
    bs = sp["baseStats"]
    return f"""
<div class="card{' mega' if entry.is_mega else ''}">
  <div class="head">{sprite_img(dex, entry.species_id)}
    <div><div class="name">{html.escape(entry.name)}</div>
      <div class="pts">{entry.points} pts · Spe {bs['spe']} · BST {sum(bs.values())}</div>
      {type_badges(sp['types'])}</div></div>
  <div class="row"><span class="lbl">Item</span>{item_img(item)}<b>{html.escape(item or '-')}</b></div>
  <div class="row"><span class="lbl">Ability</span>{html.escape(ability or '-')}</div>
  <div class="moves">{''.join(moves)}</div>
  <div class="stats">{html.escape(s.nature)} · {html.escape(evs)}</div>{extra}
</div>"""


def roster_cards(dex: Dex, roster: list[PoolEntry], sets: list[PokemonSet]) -> str:
    return CSS + '<div class="grid">' + "".join(set_card(dex, e, s) for e, s in zip(roster, sets)) + "</div>"


def composition_cards(dex: Dex, comps, best_score: float) -> str:
    out = [CSS]
    for i, c in enumerate(comps, 1):
        slots = []
        lead_ids = {e.species_id for e in c.leads}
        ordered = c.leads + [e for e in c.members if e.species_id not in lead_ids]
        for e in ordered:
            is_lead = e.species_id in lead_ids
            slots.append(f'<div class="slot{" lead" if is_lead else ""}">{sprite_img(dex, e.species_id, "")}'
                         f'<div>{html.escape(e.name)}</div><div class="pts">{"LEAD" if is_lead else "back"}</div></div>')
        tags = "".join(f'<span class="tag arch">{html.escape(a)}</span>' for a in c.archetypes) + \
               "".join(f'<span class="tag">{html.escape(r)}</span>' for r in c.roles)
        rel = max(0.0, min(1.0, c.score / best_score)) if best_score > 0 else 0
        sim = ""
        if c.sim_win is not None:
            lo, hi = c.sim_ci
            sim = (f"<div><b>Sim win {100 * c.sim_win:.0f}%</b> ({100 * lo:.0f}–{100 * hi:.0f}%, {c.sim_games} games)</div>"
                   + "".join(f'<span class="tag">{html.escape(k)}: {100 * v:.0f}%</span>' for k, v in c.per_opp.items()))
        out.append(f"""
<div class="comp"><div class="top"><div><span class="rank">#{i}</span>{tags}</div>
<div class="score">static score {c.score:.2f}<div class="bar"><div style="width:{100 * rel:.0f}%"></div></div></div></div>
<div class="mons">{''.join(slots)}</div>{sim}</div>""")
    return "".join(out)


# ------------------------------------------------------------------ team catalogue
GALLERY_CSS = """
<style>
.gal{display:grid;grid-template-columns:repeat(auto-fill,minmax(420px,1fr));gap:12px}
.tc{background:#fff;border:1px solid #e3e7ef;border-radius:16px;padding:12px 14px;box-shadow:0 1px 3px rgba(20,30,60,.06)}
.tc.sel{border-color:#5060E1;box-shadow:0 0 0 2px #dfe4ff}
.tc .t1{display:flex;align-items:center;gap:10px}
.tc .rk{font-size:26px;font-weight:800;color:#5060E1;min-width:44px}
.tc .rk.screen{color:#9aa1b2;font-size:20px}
.tc .nm{font-size:16px;font-weight:700;line-height:1.2}
.tc .st{display:inline-block;background:#efe3ff;color:#5a2ca0;border-radius:8px;padding:1px 8px;font-size:11px;font-weight:600;margin-top:2px}
.tc .ol{font-size:12.5px;color:#39405a;margin:7px 0 6px;min-height:34px}
.tc .sp{display:flex;flex-wrap:wrap;gap:0;align-items:flex-end}
.tc .sp img{width:40px;height:40px;object-fit:contain;opacity:.55}
.tc .sp img.core{width:52px;height:52px;opacity:1}
.tc .kp{display:grid;grid-template-columns:repeat(4,1fr);gap:6px;margin-top:8px}
.tc .k{background:#f6f7fb;border-radius:9px;padding:4px 7px}
.tc .k b{display:block;font-size:15px}
.tc .k span{font-size:10.5px;color:#6b7385}
.good{color:#2d8a3e}.mid{color:#b07a00}.bad{color:#c0392b}
.hm{border-collapse:collapse;font-size:11.5px}
.hm th,.hm td{padding:3px 6px;text-align:center;border:1px solid #fff}
.hm th.rot{writing-mode:vertical-rl;transform:rotate(180deg);font-weight:600;height:92px;font-size:11px}
.hm td.mon{text-align:left;white-space:nowrap;font-weight:600}
.spd{font-size:12px}
.spd .r{display:flex;align-items:center;gap:6px;margin:2px 0}
.spd .r .n{width:130px;text-align:right;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.spd .r .b{height:14px;border-radius:4px}
.spd .r.foe .n{color:#8a90a0}
.plan{border-collapse:collapse;font-size:12.5px;width:100%}
.plan td,.plan th{padding:5px 7px;border-bottom:1px solid #eef0f5;text-align:left;vertical-align:middle}
.plan img{width:40px;height:40px;object-fit:contain}
.av{display:inline-block;width:70px;height:8px;background:#eef0f5;border-radius:4px;overflow:hidden;vertical-align:middle;margin-right:5px}
.av div{height:100%}
</style>
"""


def _cls(v: float, good: float, bad: float) -> str:
    return "good" if v >= good else ("bad" if v < bad else "mid")


def gallery_cards(dex: Dex, teams: list[dict], by_name: dict, selected: str | None = None) -> str:
    out = [CSS, GALLERY_CSS, '<div class="gal">']
    for t in teams:
        core = set(t.get("core") or [])
        sprites = "".join(sprite_img(dex, by_name[n].species_id, "core" if n in core else "")
                          for n in sorted(t["roster"], key=lambda n: n not in core) if n in by_name)
        fin = t.get("finalist")
        elo = t.get("elo") if fin else t.get("screen_elo")
        win = t.get("win")
        fw = t.get("field_win")
        de = t.get("draft_expected")
        n = len(t["roster"])
        kpis = [
            (f"{elo:.0f}" if elo else "-", "Elo" + ("" if fin else " (screen)"), ""),
            (f"{100 * win:.0f}%" if win is not None else "-", "vs top teams", _cls(win or 0, .55, .45) if win is not None else ""),
            (f"{100 * fw:.0f}%" if fw is not None else "-", "vs drafted field", _cls(fw or 0, .6, .5) if fw is not None else ""),
            (f"{de:.1f}/{n}" if de is not None else "-", "draftable from seat", _cls((de or 0) / n, .85, .65) if de is not None else ""),
        ]
        kp = "".join(f'<div class="k"><b class="{c}">{v}</b><span>{html.escape(lbl)}</span></div>' for v, lbl, c in kpis)
        rk = f'<div class="rk">#{t["rank"]}</div>' if fin else f'<div class="rk screen">#{t["rank"]}</div>'
        out.append(f"""
<div class="tc{' sel' if t['id'] == selected else ''}"><div class="t1">{rk}<div>
<div class="nm">{html.escape(t['name'])}</div><span class="st">{html.escape(t.get('style') or 'Balance')}</span>
<span class="pts"> · {t['points']} pts · {n} Pokémon</span></div></div>
<div class="ol">{html.escape(t.get('one_liner') or '')}</div>
<div class="sp">{sprites}</div><div class="kp">{kp}</div></div>""")
    out.append("</div>")
    return "".join(out)


def type_heatmap(dex: Dex, roster: list[PoolEntry], chart) -> str:
    def color(m):
        return {0: "#9aa1b2", 0.25: "#2d8a3e", 0.5: "#7cc48a", 1: "#f6f7fb", 2: "#f0a39a", 4: "#c0392b"}.get(m, "#f0a39a" if m > 1 else "#7cc48a")

    def label(m):
        return {0: "0", 0.25: "¼", 0.5: "½", 1: "", 2: "2", 4: "4"}.get(m, f"{m:g}")
    head = "".join(f'<th class="rot" style="color:{TYPE_COLORS[r.type]}">{r.type}</th>' for r in chart)
    rows = []
    for j, e in enumerate(roster):
        cells = "".join(f'<td style="background:{color(r.mult[j])};color:{"#fff" if r.mult[j] in (0, 0.25, 4) else "#1d2433"}">'
                        f'{label(r.mult[j])}</td>' for r in chart)
        rows.append(f'<tr><td class="mon">{html.escape(e.name)}</td>{cells}</tr>')
    tot = "".join(f'<td style="font-weight:700;color:{"#c0392b" if r.net >= 2 else ("#2d8a3e" if r.net <= -2 else "#4a5263")}">'
                  f'{r.weak}/{r.resist + r.immune}</td>' for r in chart)
    rows.append(f'<tr><td class="mon">weak / resist</td>{tot}</tr>')
    return CSS + GALLERY_CSS + f'<table class="hm"><tr><th></th>{head}</tr>{"".join(rows)}</table>'


def speed_tiers(rows: list[tuple[str, int, bool]], mode: str = "normal") -> str:
    """rows: (name, speed, is_ours). mode: normal | tailwind (ours x2) | trickroom (reverse order)."""
    data = [(n, s * (2 if (mode == "tailwind" and ours) else 1), ours) for n, s, ours in rows]
    data.sort(key=lambda x: x[1], reverse=(mode != "trickroom"))
    mx = max(s for _, s, _ in data) or 1
    out = [CSS, GALLERY_CSS, '<div class="spd">']
    for n, s, ours in data:
        out.append(f'<div class="r{"" if ours else " foe"}"><div class="n">{html.escape(n)}</div>'
                   f'<div class="b" style="width:{280 * s / mx:.0f}px;background:{"#5060E1" if ours else "#d6d9e3"}"></div>'
                   f'<span>{s}</span></div>')
    out.append("</div>")
    return "".join(out)


def draft_plan_html(dex: Dex, plan, by_name: dict | None = None) -> str:
    rows = []
    for st in plan:
        a = st.available
        col = "#2d8a3e" if a >= 0.75 else ("#e0a100" if a >= 0.4 else "#c0392b")
        backups = " ".join(f'{sprite_img(dex, b.species_id, "")}<span class="pts">{html.escape(b.name)} ({b.points})</span>'
                           for b in st.backups)
        risk = ("very likely gone - plan on a backup" if a < 0.35 else
                f"{100 * st.gone_next:.0f}% gone by your next pick" if st.gone_next > 0.25 else "safe to wait")
        rows.append(f'<tr><td><b>R{st.round}</b><div class="pts">pick #{st.pick_no}</div></td>'
                    f'<td>{sprite_img(dex, st.entry.species_id, "")}</td><td><b>{html.escape(st.entry.name)}</b>'
                    f'<div class="pts">{st.entry.points} pts</div></td>'
                    f'<td><span class="av"><div style="width:{100 * a:.0f}%;background:{col}"></div></span>{100 * a:.0f}%</td>'
                    f'<td class="pts">{risk}</td><td>{backups}</td></tr>')
    return (CSS + GALLERY_CSS + '<table class="plan"><tr><th>Round</th><th></th><th>Take</th><th>Still available</th>'
            '<th>Risk</th><th>If sniped</th></tr>' + "".join(rows) + "</table>")


# ------------------------------------------------------------------ interactive battle board
BOARD_CSS = """
<style>
.bd{font-family:'Segoe UI',system-ui,sans-serif;color:#1d2433}
.bd .side{display:flex;gap:10px;align-items:stretch}
.bd .act{flex:1;background:#fff;border:1px solid #e3e7ef;border-radius:14px;padding:8px 10px;display:flex;gap:8px;align-items:center;min-height:96px}
.bd .act.empty{opacity:.35;justify-content:center}
.bd .act img{width:84px;height:84px;object-fit:contain}
.bd .nm{font-weight:700;font-size:14px}
.bd .hpb{height:9px;width:170px;background:#eef0f5;border-radius:5px;overflow:hidden;margin:3px 0}
.bd .hpb div{height:100%}
.bd .sm{font-size:11px;color:#6b7385}
.bd .st{display:inline-block;font-size:10px;font-weight:700;color:#fff;border-radius:6px;padding:0 5px;margin-right:3px}
.bd .bo{display:inline-block;font-size:10px;border-radius:6px;padding:0 5px;margin-right:3px;background:#eef3ff}
.bd .bo.neg{background:#fdecea}
.bd .bench{display:flex;gap:2px;align-items:center;margin:4px 0 0 4px}
.bd .bench img{width:38px;height:38px;object-fit:contain}
.bd .bench .f{filter:grayscale(1);opacity:.35}
.bd .lbl{font-size:12px;font-weight:700;color:#5060E1;margin:4px 0}
.bd .fld{display:flex;gap:6px;flex-wrap:wrap;justify-content:center;margin:8px 0}
.bd .chip{background:#efe3ff;color:#5a2ca0;border-radius:10px;padding:2px 9px;font-size:12px;font-weight:600}
.bd .chip.foe{background:#fdecea;color:#a12a1e}.bd .chip.me{background:#e6f4ea;color:#1f6b31}
</style>
"""
STATUS_COLOR = {"brn": "#E62829", "par": "#FAC000", "slp": "#9FA19F", "psn": "#9141CB", "tox": "#6a2c91", "frz": "#3DCEF3"}
COND_NAME = {"tailwind": "Tailwind", "reflect": "Reflect", "lightscreen": "Light Screen", "auroraveil": "Aurora Veil",
             "trickroom": "Trick Room", "wideguard": "Wide Guard", "quickguard": "Quick Guard", "safeguard": "Safeguard",
             "stealthrock": "Stealth Rock", "spikes": "Spikes", "toxicspikes": "Toxic Spikes", "stickyweb": "Sticky Web"}
WEATHER_NAME = {"raindance": "Rain", "sunnyday": "Sun", "sandstorm": "Sandstorm", "snowscape": "Snow", "snow": "Snow",
                "desolateland": "Harsh sun", "primordialsea": "Heavy rain", "deltastream": "Strong winds"}


def _sprite_for(dex: Dex, species: str, cls: str = "") -> str:
    sid = to_id(species)
    if sid not in dex.species:
        sid = next((k for k, v in dex.species.items() if v["name"] == species), None) or to_id(species.split("-")[0])
    if sid not in dex.species:
        return ""
    return sprite_img(dex, sid, cls)


def _mon_box(dex: Dex, m: dict | None, exact: bool, open_sheet: bool) -> str:
    if not m:
        return '<div class="act empty">empty</div>'
    pct = 0 if m["fainted"] else max(1, round(100 * m["hp"] / m["maxhp"]))
    col = "#3FA129" if pct > 50 else ("#e0a100" if pct > 20 else "#c0392b")
    hp = f"{m['hp']}/{m['maxhp']}" if exact else f"{pct}%"
    st = (f'<span class="st" style="background:{STATUS_COLOR.get(m["status"], "#888")}">{m["status"].upper()}</span>'
          if m["status"] else "")
    boosts = "".join(f'<span class="bo{" neg" if v < 0 else ""}">{STAT_LABEL.get(k, k)} {v:+d}</span>' for k, v in m["boosts"].items())
    extra = ""
    if open_sheet and m.get("item") is not None:
        extra = f'<div class="sm">{html.escape(m.get("item") or "no item")} · {html.escape(m.get("ability") or "")}</div>'
    return (f'<div class="act">{_sprite_for(dex, m["species"])}<div><div class="nm">{html.escape(m["species"])}</div>'
            f'<div class="hpb"><div style="width:{pct}%;background:{col}"></div></div>'
            f'<div class="sm">{hp} {st}{boosts}</div>{type_badges(m.get("types") or [])}{extra}</div></div>')


def _bench(dex: Dex, side: dict) -> str:
    active = {(m["species"], m["position"]) for m in side["active"] if m}
    icons = []
    for m in side["team"]:
        if (m["species"], m["position"]) in active:
            continue
        pct = 0 if m["fainted"] else round(100 * m["hp"] / m["maxhp"])
        icons.append(f'<span title="{html.escape(m["species"])} {pct}%">{_sprite_for(dex, m["species"], "f" if m["fainted"] else "")}</span>')
    return '<div class="bench"><span class="sm">bench:&nbsp;</span>' + "".join(icons) + "</div>"


def battle_board(dex: Dex, v: dict, open_sheet: bool = True) -> str:
    fld = v["field"]
    chips = []
    if fld.get("weather"):
        t = fld.get("weatherTurns")
        chips.append(f'<span class="chip">{WEATHER_NAME.get(fld["weather"], fld["weather"])}{f" ({t})" if t else ""}</span>')
    if fld.get("terrain"):
        t = fld.get("terrainTurns")
        chips.append(f'<span class="chip">{fld["terrain"].replace("terrain", " Terrain").title()}{f" ({t})" if t else ""}</span>')
    for k, t in (fld.get("pseudo") or {}).items():
        if k not in COND_NAME and k not in ("gravity", "magicroom", "wonderroom", "fairylock", "iondeluge"):
            continue  # rule markers such as sleepclausemod are stored as pseudo-weather
        chips.append(f'<span class="chip">{COND_NAME.get(k, k)}{f" ({t})" if t else ""}</span>')
    for side, cls, who in ((v["foe"], "foe", "AI"), (v["me"], "me", "You")):
        for k, t in side["conditions"].items():
            chips.append(f'<span class="chip {cls}">{who}: {COND_NAME.get(k, k)}{f" ({t})" if t else ""}</span>')
    foe_act = "".join(_mon_box(dex, m, False, open_sheet) for m in v["foe"]["active"]) or '<div class="act empty">-</div>'
    me_act = "".join(_mon_box(dex, m, True, True) for m in v["me"]["active"]) or '<div class="act empty">-</div>'
    return (CSS + BOARD_CSS + '<div class="bd">'
            f'<div class="lbl">AI</div><div class="side">{foe_act}</div>{_bench(dex, v["foe"])}'
            f'<div class="fld">{"".join(chips) or "<span class=sm>no field effects</span>"}</div>'
            f'<div class="lbl">You</div><div class="side">{me_act}</div>{_bench(dex, v["me"])}</div>')


def preview_cards(dex: Dex, team: list[dict], title: str) -> str:
    icons = "".join(f'<div class="slot">{_sprite_for(dex, m["species"])}<div>{html.escape(m["species"])}</div>'
                    f'<div class="pts">{html.escape(m.get("item") or "")}</div></div>' for m in team)
    return CSS + f'<div class="comp"><b>{html.escape(title)}</b><div class="mons">{icons}</div></div>'
