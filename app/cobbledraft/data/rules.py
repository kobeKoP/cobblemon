"""Tournament rules as data (config/tournaments/<name>/rules.yaml)."""
from __future__ import annotations

from pathlib import Path

import yaml
from pydantic import BaseModel, Field

from ..paths import TOURNAMENTS_DIR


class DraftRules(BaseModel):
    type: str = "snake"
    players: int = 6
    budget: int
    roster_min: int
    roster_max: int
    exclusive_picks: bool = True


class BattleRules(BaseModel):
    game_type: str = "doubles"
    level: int = 50
    bring: int = 6
    pick: int = 4
    best_of: int = 5
    timer: dict = Field(default_factory=dict)


class Gimmicks(BaseModel):
    tera: bool = False
    mega: bool = True
    max_mega_per_battle: int = 1
    dynamax: bool = False
    z_moves: bool = False


class Clauses(BaseModel):
    species_clause: str = "evolution_line"  # evolution_line | species | none
    item_clause: int = 1
    sleep_clause: bool = True
    ohko_clause: bool = True
    evasion_clause: bool = True


class Banned(BaseModel):
    species: list[str] = Field(default_factory=list)
    items: list[str] = Field(default_factory=list)
    moves: list[str] = Field(default_factory=list)
    abilities: list[str] = Field(default_factory=list)


class BannedCombo(BaseModel):
    name: str
    item: str | None = None
    move: str | None = None
    ability: str | None = None
    item_is_berry: bool = False
    note: str | None = None


class EngineConfig(BaseModel):
    mod: str = "gen9"
    base_format: str = "gen9doublescustomgame"
    extra_rules: list[str] = Field(default_factory=list)

    @property
    def format_id(self) -> str:
        return self.base_format + ("@@@" + ",".join(self.extra_rules) if self.extra_rules else "")


class UsageConfig(BaseModel):
    dir: str = "data/usage"
    sources: list[str] = Field(default_factory=list)
    spread_format: str = "evs"  # evs | champions_sp


class Rules(BaseModel):
    name: str
    draftboard: str = "draftboard.csv"
    draft: DraftRules
    battle: BattleRules
    mutable_between_matches: list[str] = Field(default_factory=list)
    locked_after_draft: list[str] = Field(default_factory=list)
    gimmicks: Gimmicks = Field(default_factory=Gimmicks)
    clauses: Clauses = Field(default_factory=Clauses)
    banned: Banned = Field(default_factory=Banned)
    banned_combos: list[BannedCombo] = Field(default_factory=list)
    engine: EngineConfig = Field(default_factory=EngineConfig)
    usage: UsageConfig = Field(default_factory=UsageConfig)

    folder: Path | None = None

    @property
    def draftboard_path(self) -> Path:
        assert self.folder is not None
        return self.folder / self.draftboard


def load_rules(tournament: str | Path) -> Rules:
    folder = Path(tournament)
    if not folder.is_absolute() and not folder.exists():
        folder = TOURNAMENTS_DIR / str(tournament)
    data = yaml.safe_load((folder / "rules.yaml").read_text(encoding="utf-8"))
    rules = Rules(**data)
    rules.folder = folder
    return rules
