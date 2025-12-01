"""
load_json_or_jsonc.py
---------------------
Loads .json (strict) or .jsonc (with comments).
- Supports // line comments and /* block */ comments.
"""

from __future__ import annotations
import json
import re
from pathlib import Path
from typing import Any

_COMMENT_RE = re.compile(
    r"//.*?$|/\*.*?\*/",
    re.DOTALL | re.MULTILINE
)

def load_json_or_jsonc(path: Path) -> Any:
    text = path.read_text(encoding="utf-8")
    if path.suffix.lower() == ".jsonc":
        text = _COMMENT_RE.sub("", text)
    return json.loads(text)
