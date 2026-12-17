"""Load versioned prompts from prompts/*.md (YAML front matter + body). Version and hash go into the trace."""
import hashlib
from dataclasses import dataclass
from functools import lru_cache

import yaml

from src.config import PROMPTS_DIR


@dataclass(frozen=True)
class Prompt:
    name: str
    version: str
    sha: str
    text: str


@lru_cache(maxsize=None)
def load_prompt(name: str) -> Prompt:
    raw = (PROMPTS_DIR / f"{name}.md").read_text(encoding="utf-8")
    _, header, body = raw.split("---", 2)
    meta = yaml.safe_load(header)
    return Prompt(name=name, version=str(meta["version"]), sha=hashlib.sha256(raw.encode()).hexdigest()[:12],
                  text=body.strip())
