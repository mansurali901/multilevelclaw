from __future__ import annotations
import os
import json
import hashlib
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Dict, List, Optional

import yaml  # pip install pyyaml


STATE_FILE = ".agent-state.json"
TASK_FILE = "case_study.md"

@dataclass
class Action:
    type: str
    payload: Dict[str, Any]

def find_task_files(repo_root: Path) -> List[Path]:
    return list(repo_root.rglob(TASK_FILE))

def load_task_md(task_path: Path) -> Dict[str, Any]:
    text = task_path.read_text(encoding="utf-8")

    # Parse YAML front matter if present
    if text.startswith("---"):
        parts = text.split("---", 2)
        if len(parts) >= 3:
            _, front, body = parts[0], parts[1], parts[2]
            meta = yaml.safe_load(front) or {}
            meta["__body__"] = body.strip()
            return meta

    # Fallback: treat whole file as body
    return {"__body__": text.strip()}
def task_fingerprint(task_dict: Dict[str, Any]) -> str:
    raw = json.dumps(task_dict, sort_keys=True, ensure_ascii=False).encode("utf-8")
    return hashlib.sha256(raw).hexdigest()
def load_state(repo_root: Path) -> Dict[str, Any]:
    p = repo_root / STATE_FILE
    if p.exists():
        return json.loads(p.read_text(encoding="utf-8"))
    return {"completed": []}
def save_state(repo_root: Path, state: Dict[str, Any]) -> None:
    (repo_root / STATE_FILE).write_text(json.dumps(state, indent=2), encoding="utf-8")

def run_on_folder_of_repos(repo_root: Path):
    pass
def main():
    # Example: point to a folder that contains multiple git repos
    run_on_folder_of_repos(Path("./repos"))

if __name__ == "__main__":
    main()
