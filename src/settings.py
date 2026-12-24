"""Paths are independent of the invoking working directory."""
from pathlib import Path
import yaml

ROOT = Path(__file__).resolve().parents[1]

def config() -> dict:
    return yaml.safe_load((ROOT / "configs/default.yaml").read_text())
