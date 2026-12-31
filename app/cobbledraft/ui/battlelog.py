"""Turns Showdown protocol lines into readable battle text (subset of the official client's formatter)."""
from __future__ import annotations

import html
import re

STATUS = {"brn": "burned", "par": "paralyzed", "slp": "put to sleep", "psn": "poisoned", "tox": "badly poisoned", "frz": "frozen"}
STAT = {"atk": "Attack", "def": "Defense", "spa": "Sp. Atk", "spd": "Sp. Def", "spe": "Speed", "accuracy": "accuracy", "evasion": "evasiveness"}
WEATHER = {"RainDance": "It started to rain!", "SunnyDay": "The sunlight turned harsh!", "Sandstorm": "A sandstorm kicked up!",
           "Snowscape": "It started to snow!", "Snow": "It started to snow!", "none": "The weather cleared up."}


def _who(ident: str, me: str = "p1") -> str:
    """'p2a: Rillaboom' -> 'the opposing Rillaboom' / 'Rillaboom'."""
    m = re.match(r"(p\d)[a-d]?: (.*)", ident or "")
    if not m:
        return ident or ""
    side, name = m.groups()
    return name if side == me else f"the opposing {name}"


def _pct(hpstr: str) -> str:
    m = re.match(r"(\d+)/(\d+)", hpstr or "")
    if not m:
        return "0%" if "fnt" in (hpstr or "") else (hpstr or "")
    return f"{round(100 * int(m.group(1)) / int(m.group(2)))}%"


def _src(parts: list[str]) -> str:
    for p in parts:
        if p.startswith("[from]"):
            return p[6:].strip().replace("item: ", "").replace("ability: ", "")
    return ""


def format_lines(lines: list[str], me: str = "p1") -> list[tuple[str, str]]:
    """Returns (kind, html) rows. kind: turn | mv | dmg | info | ko | win | good | bad."""
    out: list[tuple[str, str]] = []
    # "|split|pN" is followed by an exact line and its public duplicate: keep the first, drop the second
    state = 0  # 0 normal, 1 = next line is the kept one, 2 = next line is the duplicate
    for raw in lines:
        if raw.startswith("|split|"):
            state = 1
            continue
        if state == 2:
            state = 0
            continue
        if state == 1:
            state = 2
        parts = raw.split("|")[1:]
        if not parts:
            continue
        tag, a = parts[0], parts[1:]
        h = lambda s: html.escape(s)  # noqa: E731
        w = lambda i: h(_who(a[i], me)) if len(a) > i else ""  # noqa: E731
        if tag == "turn":
            out.append(("turn", f"Turn {a[0]}"))
        elif tag == "move":
            tgt = f" → {w(2)}" if len(a) > 2 and a[2] and a[2] != a[0] and not a[2].startswith("[") else ""
            miss = " (missed)" if "[miss]" in a else ""
            out.append(("mv", f"<b>{w(0)}</b> used <b>{h(a[1])}</b>{tgt}{miss}"))
        elif tag == "switch" or tag == "drag":
            out.append(("info", f"{'You' if a[0].startswith(me) else 'The AI'} sent out <b>{h(a[1].split(',')[0])}</b>"))
        elif tag == "-damage":
            src = _src(a)
            hp = _pct(a[1])
            note = f" ({h(src)})" if src else ""
            out.append(("dmg", f"{w(0)} → {hp}{note}"))
        elif tag == "-heal":
            src = _src(a)
            out.append(("good" if a[0].startswith(me) else "info", f"{w(0)} healed to {_pct(a[1])}" + (f" ({h(src)})" if src else "")))
        elif tag == "faint":
            out.append(("ko", f"{w(0)} fainted!"))
        elif tag == "-supereffective":
            out.append(("info", "It's super effective!"))
        elif tag == "-resisted":
            out.append(("info", "It's not very effective..."))
        elif tag == "-immune":
            out.append(("info", f"It doesn't affect {w(0)}."))
        elif tag == "-crit":
            out.append(("info", f"A critical hit on {w(0)}!"))
        elif tag == "-miss":
            out.append(("info", f"{w(0)} missed."))
        elif tag == "-fail":
            out.append(("info", "But it failed!"))
        elif tag in ("-boost", "-unboost"):
            n = int(a[2]) if len(a) > 2 and a[2].lstrip("-").isdigit() else 1
            word = {1: "rose", 2: "rose sharply", 3: "rose drastically"}.get(n, "rose") if tag == "-boost" else \
                   {1: "fell", 2: "harshly fell", 3: "severely fell"}.get(n, "fell")
            out.append(("info", f"{w(0)}'s {STAT.get(a[1], a[1])} {word}!"))
        elif tag == "-status":
            out.append(("info", f"{w(0)} was {STATUS.get(a[1], a[1])}!"))
        elif tag == "-curestatus":
            out.append(("info", f"{w(0)} is no longer {STATUS.get(a[1], a[1])}."))
        elif tag == "-weather":
            if "[upkeep]" not in a:
                out.append(("info", WEATHER.get(a[0], f"Weather: {h(a[0])}")))
        elif tag == "-fieldstart":
            out.append(("info", f"{h(a[0].replace('move: ', ''))} started!"))
        elif tag == "-fieldend":
            out.append(("info", f"{h(a[0].replace('move: ', ''))} ended."))
        elif tag == "-sidestart":
            who = "Your side" if a[0].startswith(me) else "The AI's side"
            out.append(("info", f"{who}: {h(a[1].replace('move: ', ''))} started!"))
        elif tag == "-sideend":
            who = "Your side" if a[0].startswith(me) else "The AI's side"
            out.append(("info", f"{who}: {h(a[1].replace('move: ', ''))} wore off."))
        elif tag == "-mega":
            out.append(("good" if a[0].startswith(me) else "bad", f"<b>{w(0)}</b> Mega Evolved!"))
        elif tag == "-activate" and len(a) > 1:
            out.append(("info", f"{w(0)}: {h(a[1].replace('move: ', '').replace('ability: ', '').replace('item: ', ''))}"))
        elif tag == "-ability":
            out.append(("info", f"{w(0)}'s {h(a[1])}"))
        elif tag in ("-enditem",):
            out.append(("info", f"{w(0)}'s {h(a[1])} was used up / removed."))
        elif tag == "-item":
            out.append(("info", f"{w(0)} has {h(a[1])}."))
        elif tag == "cant":
            out.append(("info", f"{w(0)} can't move ({h(a[1])})."))
        elif tag == "-start" and len(a) > 1:
            out.append(("info", f"{w(0)}: {h(a[1].replace('move: ', ''))}"))
        elif tag == "-singleturn" and len(a) > 1:
            out.append(("info", f"{w(0)}: {h(a[1].replace('move: ', ''))}"))
        elif tag == "win":
            out.append(("win", f"{h(a[0])} won the battle!"))
        elif tag == "tie":
            out.append(("win", "The battle ended in a tie."))
    return out


LOG_CSS = """<style>
.bl{font-family:'Segoe UI',system-ui,sans-serif;font-size:13px;line-height:1.45;color:#1d2433}
.bl .turn{margin-top:8px;font-weight:800;color:#5060E1;border-bottom:1px solid #e3e7ef}
.bl .mv{margin-top:3px}.bl .dmg{color:#4a5263;padding-left:14px}.bl .info{color:#4a5263;padding-left:14px;font-style:italic}
.bl .ko{color:#c0392b;font-weight:700;padding-left:14px}.bl .good{color:#2d8a3e;padding-left:14px}.bl .bad{color:#c0392b;padding-left:14px}
.bl .win{margin-top:8px;font-weight:800;font-size:15px}
</style>"""


def log_html(rows: list[tuple[str, str]]) -> str:
    return LOG_CSS + '<div class="bl">' + "".join(f'<div class="{k}">{t}</div>' for k, t in rows) + "</div>"
