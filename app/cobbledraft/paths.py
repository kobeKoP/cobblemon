from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
CONFIG_DIR = ROOT / "config"
TOURNAMENTS_DIR = CONFIG_DIR / "tournaments"
DATA_DIR = ROOT / "data"
DEX_DIR = DATA_DIR / "dex"
CACHE_DIR = DATA_DIR / "cache"
SIM_CORE_DIR = ROOT / "sim-core"
