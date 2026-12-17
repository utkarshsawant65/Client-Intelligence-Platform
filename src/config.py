"""Run-wide constants. The only place AS_OF, paths and model settings are defined."""
import os
from datetime import date
from pathlib import Path

# "Today" for all business logic (data extract date). Never use date.today() / datetime.now().
AS_OF = date(2026, 11, 1)

ROOT = Path(__file__).resolve().parents[1]
DATA_DIR = ROOT / "data"
DB_PATH = DATA_DIR / "client_intel.db"
CONFIG_DIR = ROOT / "config"
PROMPTS_DIR = ROOT / "prompts"
OUTPUTS_DIR = ROOT / "outputs"

# --- LLM -------------------------------------------------------------------
# Claude Opus 5.5 rejects temperature/top_p/top_k and disabled thinking: control cost/depth with effort.
MODEL = os.environ.get("LLM_MODEL", "claude-opus-5-5")
EFFORT = {"planner": "low", "writer": "medium", "verifier_l2": "low", "judge": "low"}
MAX_TOKENS = {"planner": 4000, "writer": 16000, "verifier_l2": 8000, "judge": 4000}

# Fallback chain: Claude -> local Ollama model (if reachable) -> code-only briefing. LLM_FALLBACK=none disables Ollama.
LLM_FALLBACK = os.environ.get("LLM_FALLBACK", "ollama")
OLLAMA_HOST = os.environ.get("OLLAMA_HOST", "http://localhost:11434")
OLLAMA_MODEL = os.environ.get("OLLAMA_MODEL", "llama3.2")

# USD per 1M tokens, used only to report cost in trace.jsonl.
PRICING_PER_MTOK = {
    "claude-opus-5-5": {"input": 4.00, "output": 20.00},
}

# --- Analysis defaults -----------------------------------------------------
SUPPORT_WINDOW_DAYS = 180
MIN_MONTHS_FOR_TREND = 6
NOTE_STALE_DAYS = 180          # meeting notes older than this are flagged as possibly out of date
TREND_WINDOW_MONTHS = 3
