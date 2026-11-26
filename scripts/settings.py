"""Paths of the input and output files (settings.env, overridden by settings.local.env; environment variables take
precedence over both). Same rules as scripts/settings.sh."""
import os
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent


def _load():
    values = {}
    for name in ("settings.env", "settings.local.env"):
        path = PROJECT_ROOT / name
        if not path.exists():
            continue
        for line in path.read_text().splitlines():
            line = line.split("#", 1)[0].strip()
            if "=" in line:
                key, value = line.split("=", 1)
                values[key.strip()] = value.strip()
    for key in ("DATA_DIR", "INSTANCES_DIR", "EXPERIMENTS_DIR", "LOGS_DIR"):
        if key in os.environ:
            values[key] = os.environ[key]
    return values


_values = _load()
DATA_DIR = (PROJECT_ROOT / _values["DATA_DIR"]).resolve()
INSTANCES_DIR = DATA_DIR / _values["INSTANCES_DIR"]
EXPERIMENTS_DIR = DATA_DIR / _values["EXPERIMENTS_DIR"]
LOGS_DIR = DATA_DIR / _values["LOGS_DIR"]
TABLES_DIR = EXPERIMENTS_DIR / "tables"
