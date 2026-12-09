"""Small config helper: loads a .env file (if present) and finds API keys."""
import os
from pathlib import Path

ROOT = Path(__file__).resolve().parent
DATA_DIR = ROOT / "data"


def load_env() -> None:
    """Read KEY=VALUE lines from .env into os.environ (no extra library needed)."""
    path = ROOT / ".env"
    if not path.exists():
        return
    for line in path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        key = key.strip()
        value = value.strip().strip('"').strip("'")
        if key and value and key not in os.environ:
            os.environ[key] = value


load_env()

ENV_KEY_NAMES = {
    "gemini": ["GEMINI_API_KEY", "GOOGLE_API_KEY"],
    "groq": ["GROQ_API_KEY"],
    "claude": ["ANTHROPIC_API_KEY"],
}


def env_key(provider: str) -> str:
    for name in ENV_KEY_NAMES.get(provider, []):
        value = os.environ.get(name, "").strip()
        if value:
            return value
    return ""


def default_provider() -> str:
    wanted = os.environ.get("LLM_PROVIDER", "").strip().lower()
    if wanted in ("gemini", "groq", "claude", "offline"):
        return wanted
    for provider in ("gemini", "groq", "claude"):
        if env_key(provider):
            return provider
    return "offline"
