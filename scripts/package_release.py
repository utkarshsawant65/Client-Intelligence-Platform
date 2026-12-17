"""Build a release zip from the project, honouring .gitignore, and refuse to package anything secret.

    python scripts/package_release.py          # -> dist/client-intelligence-agent.zip
    python scripts/package_release.py client-intelligence-agent-v2.zip   # another name; earlier zips are kept

Use this instead of zipping the folder by hand: the folder contains a real API key in .env and personal files
that .gitignore keeps out of git, and a manual zip would include them.
"""
import fnmatch
import re
import sys
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "dist" / "client-intelligence-agent.zip"
ALWAYS_EXCLUDE = [".git/", "dist/", ".venv/", "__pycache__/"]
KEY_PATTERN = re.compile(rb"sk-ant-[A-Za-z0-9_-]{20,}")
FORBIDDEN_NAMES = {".env"}
FORBIDDEN_SUFFIXES = (".docx", ".zip")


def ignore_rules() -> tuple[list[str], list[str]]:
    rules, negations = list(ALWAYS_EXCLUDE), []
    for line in (ROOT / ".gitignore").read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if line and not line.startswith("#"):
            (negations if line.startswith("!") else rules).append(line.lstrip("!"))
    return rules, negations


def ignored(rel: str, rules: list[str], negations: list[str]) -> bool:
    def match(pattern: str) -> bool:
        if pattern.endswith("/"):
            return rel.startswith(pattern) or f"/{pattern}" in f"/{rel}"
        name = rel.rsplit("/", 1)[-1]
        return fnmatch.fnmatch(rel, pattern) or fnmatch.fnmatch(name, pattern)
    return any(match(p) for p in rules) and not any(match(p) for p in negations)


def files_to_package() -> list[Path]:
    rules, negations = ignore_rules()
    return sorted(p for p in ROOT.rglob("*") if p.is_file()
                  and not ignored(p.relative_to(ROOT).as_posix(), rules, negations))


def check_safe(files: list[Path]) -> list[str]:
    problems = []
    for p in files:
        rel = p.relative_to(ROOT).as_posix()
        if p.name in FORBIDDEN_NAMES or p.suffix.lower() in FORBIDDEN_SUFFIXES:
            problems.append(f"forbidden file: {rel}")
        if p.stat().st_size < 5_000_000 and KEY_PATTERN.search(p.read_bytes()):
            problems.append(f"looks like an API key inside: {rel}")
    return problems


def main(name: str | None = None) -> int:
    out = OUT.with_name(name) if name else OUT
    files = files_to_package()
    problems = check_safe(files)
    if problems:
        print("REFUSING to package:\n  " + "\n  ".join(problems))
        return 1
    out.parent.mkdir(exist_ok=True)
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as z:
        for p in files:
            z.write(p, Path("client-intelligence-agent") / p.relative_to(ROOT))
    print(f"Packaged {len(files)} files -> {out} ({out.stat().st_size / 1e6:.1f} MB). No secrets found.")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1] if len(sys.argv) > 1 else None))
