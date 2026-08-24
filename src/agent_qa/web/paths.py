from __future__ import annotations

from pathlib import Path


def find_project_root() -> Path:
    cwd = Path.cwd().resolve()
    for candidate in [cwd, *cwd.parents]:
        if (candidate / "scenarios").is_dir() and (candidate / "pyproject.toml").exists():
            return candidate
    here = Path(__file__).resolve()
    for candidate in here.parents:
        if (candidate / "scenarios").is_dir():
            return candidate
    return cwd
