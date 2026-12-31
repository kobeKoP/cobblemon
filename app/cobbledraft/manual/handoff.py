"""Manual Claude hand-off: things that can't be computed reliably are exported as a ready-to-paste
prompt; the answer is pasted back and validated before the app uses it."""
from __future__ import annotations

from pathlib import Path

from ..data.dex import to_id
from ..data.legality import check_set
from ..data.sets import SetLibrary, export_set, import_paste
from ..paths import ROOT

OUT_DIR = ROOT / "manual"


def export_sets_prompt(lib: SetLibrary, only_generated: bool = True, names: list[str] | None = None) -> Path:
    rules, dex = lib.rules, lib.dex
    targets = [e for e in lib.pool.values()
               if (names and to_id(e.name) in {to_id(n) for n in names}) or
               (not names and (not only_generated or lib.info(e.species_id).source == "generated"))]
    parts = [
        f"I'm preparing for a Pokémon doubles tournament ({rules.name}). Format: VGC-style doubles, level 50, "
        f"bring {rules.battle.bring} pick {rules.battle.pick}, no Terastallization, max 1 Mega per battle, item clause, "
        f"Gen 9 mechanics (Cobblemon / Pokémon Showdown). Banned: {', '.join(c.name for c in rules.banned_combos)}.",
        "",
        "For each Pokémon below, write ONE competitive doubles set in Showdown paste format "
        "(Name @ Item / Ability / EVs / Nature / 4 moves). Only use moves from its legal move list. "
        "Prefer Protect, spread moves, speed control and support where sensible. Reply with ONLY the pastes, "
        "separated by blank lines.",
        "",
    ]
    for e in targets:
        party = dex.species[e.party_id]
        legal = sorted(dex.moves[m]["name"] for m in lib._legal_moves(e) if m in dex.moves
                       and not dex.moves[m].get("isNonstandard"))
        parts += [f"## {party['name']}{' (holding its Mega Stone: ' + dex.items[e.mega_stone]['name'] + ')' if e.mega_stone else ''}",
                  f"Types: {'/'.join(dex.species[e.species_id]['types'])}; base stats: {dex.species[e.species_id]['baseStats']}; "
                  f"abilities: {', '.join(party['abilities'].values())}",
                  f"Current (auto-generated) set:\n{export_set(lib.info(e.species_id).base, dex)}",
                  f"Legal moves: {', '.join(legal)}", ""]
    OUT_DIR.mkdir(exist_ok=True)
    path = OUT_DIR / "prompt_sets.md"
    path.write_text("\n".join(parts), encoding="utf-8")
    return path


def import_sets(lib: SetLibrary, paste_file: Path, name: str = "claude_sets") -> tuple[Path, list[str]]:
    """Validate a pasted answer and store it as manual sets for this tournament (used with top priority)."""
    text = paste_file.read_text(encoding="utf-8")
    sets = import_paste(text)
    problems = []
    for s in sets:
        sid = s.species
        if sid not in lib.dex.species:
            problems.append(f"unknown species {s.species}")
            continue
        problems += check_set(s, lib.rules, lib.dex)
    dest_dir = lib.rules.folder / "sets"
    dest_dir.mkdir(exist_ok=True)
    dest = dest_dir / f"{name}.txt"
    if not problems:
        dest.write_text(text, encoding="utf-8")
    return dest, problems


def export_gameplan_prompt(report_md: Path) -> Path:
    text = report_md.read_text(encoding="utf-8")
    prompt = ("Below is a simulation report for my Pokémon doubles draft-league team (numbers come from thousands of "
              "simulated battles plus damage calcs). Write a concise, practical game plan for the match: "
              "team preview choice, turn-1 lead options and what to click, win conditions, what to avoid, and how to "
              "adapt between games of the Bo5. Point out anything in the numbers that looks like an AI artefact "
              "rather than real strategy.\n\n" + text)
    OUT_DIR.mkdir(exist_ok=True)
    path = OUT_DIR / f"prompt_gameplan_{report_md.stem}.md"
    path.write_text(prompt, encoding="utf-8")
    return path
