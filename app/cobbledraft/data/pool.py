"""Draftboard CSV -> list of draftable entries mapped to Showdown species ids.

The CSV format (drafteon export) is read by header name, so column order may change.
Ambiguous names can be fixed without code changes in <tournament>/name_overrides.yaml:
    "Some CSV Name": showdownspeciesid
"""
from __future__ import annotations

import csv
from dataclasses import dataclass
from pathlib import Path

import yaml

from .dex import Dex, get_dex, to_id
from .rules import Rules

# CSV variant token -> candidate Showdown forme suffixes (first match wins).
VARIANT_FORMES: dict[str, list[str]] = {
    "": [""],
    "MEGA": ["Mega"],
    "MEGA_X": ["Mega-X"],
    "MEGA_Y": ["Mega-Y"],
    "MEGA_Z": ["Mega-Z"],
    "FEMALE": ["F"],
    "MALE": ["", "M"],
    "AVERAGE": [""],
    "MIDDAY": [""],
    "PALDEA_BLAZE_BREED": ["Paldea-Blaze"],
    "PALDEA_COMBAT_BREED": ["Paldea-Combat"],
    "PALDEA_AQUA_BREED": ["Paldea-Aqua"],
}


@dataclass(frozen=True)
class PoolEntry:
    name: str          # display name from CSV
    species_id: str    # showdown id of the form used in battle (megas -> the mega forme)
    party_id: str      # form that sits in the party (megas -> base form)
    points: int
    allowed: bool
    is_mega: bool
    mega_stone: str | None
    line: str          # evolution-line root (species clause)


def _guess(dex: Dex, num: int, variant: str) -> str | None:
    candidates = dex.by_num.get(num, [])
    formes = VARIANT_FORMES.get(variant)
    if formes is None:
        formes = ["-".join(p.capitalize() for p in variant.split("_"))]
    for forme in formes:
        for sid in candidates:
            if to_id(dex.species[sid]["forme"]) == to_id(forme):
                return sid
    # looser: forme contains the variant token
    vid = to_id(variant)
    hits = [sid for sid in candidates if vid and vid in to_id(dex.species[sid]["forme"])]
    return hits[0] if len(hits) == 1 else None


def load_pool(rules: Rules, dex: Dex | None = None, only_allowed: bool = True) -> tuple[list[PoolEntry], list[str]]:
    dex = dex or get_dex()
    overrides_path = rules.folder / "name_overrides.yaml"
    overrides = yaml.safe_load(overrides_path.read_text(encoding="utf-8")) if overrides_path.exists() else {}
    overrides = overrides or {}
    banned = {to_id(s) for s in rules.banned.species}

    entries: list[PoolEntry] = []
    unmapped: list[str] = []
    with Path(rules.draftboard_path).open(encoding="utf-8-sig", newline="") as fh:
        for row in csv.DictReader(fh):
            allowed = row["State"].strip().upper() == "ALLOWED"
            if only_allowed and not allowed:
                continue
            name = row["FullName"].strip()
            sid = overrides.get(name)
            if sid is None:
                sid = _guess(dex, int(row["PokedexNumber"]), row.get("Variant", "").strip().upper())
            if sid is None or sid not in dex.species:
                unmapped.append(name)
                continue
            if sid in banned or dex.out_of_battle_form(sid) in banned:
                continue
            s = dex.species[sid]
            entries.append(PoolEntry(
                name=name,
                species_id=sid,
                party_id=dex.out_of_battle_form(sid),
                points=int(row["Points"] or 0),
                allowed=allowed,
                is_mega=bool(s.get("isMega")),
                mega_stone=to_id(s["requiredItem"]) if s.get("isMega") and s.get("requiredItem") else None,
                line=dex.line_root(sid),
            ))
    return entries, unmapped
