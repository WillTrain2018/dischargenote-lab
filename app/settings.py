"""Reads settings.toml and the API key in .env."""
import os
import pathlib

try:
    import tomllib
except ModuleNotFoundError:          # Python 3.10
    import tomli as tomllib

from dotenv import load_dotenv

ROOT = pathlib.Path(__file__).resolve().parent.parent
load_dotenv(ROOT / ".env")
SETTINGS = tomllib.loads((ROOT / "settings.toml").read_text())


def mode():
    """'live' calls the Claude API. 'practice' uses app/practice_model.py."""
    wanted = os.environ.get("LAB_MODE") or SETTINGS["mode"]
    if wanted == "auto":
        return "live" if os.environ.get("ANTHROPIC_API_KEY") else "practice"
    return wanted
