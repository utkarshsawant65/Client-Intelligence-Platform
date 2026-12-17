"""PostToolUse hook: run `pytest -q` after Claude Code edits a .py file in src/, tests/ or evals/.

Exit 0  -> tests pass, nothing to run, or no tests collected yet.
Exit 2  -> tests fail; stderr is fed back to Claude so it fixes them before moving on.
"""
import json
import re
import subprocess
import sys
from pathlib import Path

PROJECT = Path(__file__).resolve().parents[2]
WATCHED = ("src", "tests", "evals")
NO_TESTS_COLLECTED = 5


def edited_file() -> Path | None:
    try:
        payload = json.load(sys.stdin)
    except json.JSONDecodeError:
        return None
    raw = (payload.get("tool_input") or {}).get("file_path")
    if not raw:
        return None
    if re.match(r"^/[a-zA-Z]/", raw):  # Git Bash style /c/dev/... -> C:/dev/...
        raw = f"{raw[1]}:{raw[2:]}"
    return Path(raw).resolve()


def python_exe() -> str:
    """Prefer the project venv so tests run against requirements.txt, not the global Python."""
    for rel in (".venv/Scripts/python.exe", ".venv/bin/python"):
        candidate = PROJECT / rel
        if candidate.exists():
            return str(candidate)
    return sys.executable


def is_watched(path: Path) -> bool:
    if path.suffix != ".py":
        return False
    try:
        rel = path.relative_to(PROJECT)
    except ValueError:
        return False
    return rel.parts[0] in WATCHED


def main() -> int:
    path = edited_file()
    if path is None or not is_watched(path):
        return 0
    result = subprocess.run(
        [python_exe(), "-m", "pytest", "-q", "-x", "--no-header", "-p", "no:cacheprovider"],
        cwd=PROJECT, capture_output=True, text=True,
    )
    if result.returncode in (0, NO_TESTS_COLLECTED):
        return 0
    tail = "\n".join((result.stdout + result.stderr).splitlines()[-40:])
    print(f"pytest failed after editing {path.name}. Fix before continuing (CLAUDE.md rule 2):\n{tail}",
          file=sys.stderr)
    return 2


if __name__ == "__main__":
    sys.exit(main())
