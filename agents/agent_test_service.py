from __future__ import annotations
import os
import json
import hashlib
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Dict, List, Optional

import yaml  # pip install pyyaml


STATE_FILE = ".agent-state.json"


@dataclass
class Action:
    type: str
    payload: Dict[str, Any]


def find_task_files(repo_root: Path) -> List[Path]:
    return list(repo_root.rglob("task.md"))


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


# ------------------ Action implementations (local) ------------------

def action_run_tests(repo_root: Path, cmd: str) -> None:
    # Guardrail: allowlist commands if needed
    # For now: very conservative example (no shell=True).
    import subprocess
    parts = cmd.split()
    subprocess.run(parts, cwd=str(repo_root), check=True)


def action_edit_file(repo_root: Path, path: str, find: str, replace_with: str) -> None:
    p = repo_root / path
    text = p.read_text(encoding="utf-8")
    if find not in text:
        raise ValueError(f"'{find}' not found in {path}")
    p.write_text(text.replace(find, replace_with), encoding="utf-8")


def execute_actions(repo_root: Path, actions: List[Action]) -> None:
    for a in actions:
        if a.type == "run_tests":
            action_run_tests(repo_root, a.payload["cmd"])
        elif a.type == "edit_file":
            action_edit_file(
                repo_root,
                a.payload["path"],
                a.payload["replace"]["find"],
                a.payload["replace"]["with"],
            )
        else:
            raise ValueError(f"Unsupported action type: {a.type}")


def parse_actions(task_dict: Dict[str, Any]) -> List[Action]:
    raw = task_dict.get("actions", [])
    if not isinstance(raw, list):
        raise ValueError("actions must be a list")
    actions: List[Action] = []
    for item in raw:
        actions.append(Action(type=item["type"], payload=item))
    return actions


# ------------------ Main agent loop ------------------

def run_agent_on_repo(repo_root: Path) -> None:
    task_files = find_task_files(repo_root)
    if not task_files:
        return

    state = load_state(repo_root)

    for task_path in task_files:
        task = load_task_md(task_path)
        fp = task_fingerprint(task)
        task_id = task.get("id") or f"{task_path.as_posix()}:{fp[:8]}"

        if task_id in state["completed"]:
            continue

        actions = parse_actions(task)

        # Optional: dry-run mode first
        execute_actions(repo_root, actions)

        state["completed"].append(task_id)
        save_state(repo_root, state)
        print(f"[DONE] {repo_root.name}: {task_id}")


def run_on_folder_of_repos(parent: Path) -> None:
    for child in parent.iterdir():
        if child.is_dir() and (child / ".git").exists():
            run_agent_on_repo(child)


if __name__ == "__main__":
    # Example: point to a folder that contains multiple git repos
    run_on_folder_of_repos(Path("./repos"))