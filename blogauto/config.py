"""설정 파일(config.yaml)과 작업 상태(state.json) 관리."""
from __future__ import annotations

import json
import os
from datetime import date
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parent.parent
CONFIG_PATH = ROOT / "config.yaml"
STATE_PATH = ROOT / "state.json"
WORK_DIR = ROOT / "work"
PROFILE_DIR = ROOT / ".browser_profile"
LOG_DIR = ROOT / "logs"


def load_config(path: Path = CONFIG_PATH) -> dict:
    if not path.exists():
        raise SystemExit(
            f"{path.name} 이 없습니다. config.example.yaml 을 config.yaml 로 복사해서 값을 채워주세요."
        )
    with open(path, encoding="utf-8") as f:
        cfg = yaml.safe_load(f)
    for key in ("youtube", "author", "claude", "post", "naver"):
        cfg.setdefault(key, {})
    return cfg


def load_state() -> dict:
    if STATE_PATH.exists():
        with open(STATE_PATH, encoding="utf-8") as f:
            return json.load(f)
    return {"posts": {}, "last_run_date": None}


def save_state(state: dict) -> None:
    tmp = STATE_PATH.with_suffix(".tmp")
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(state, f, ensure_ascii=False, indent=2)
    os.replace(tmp, STATE_PATH)


def already_ran_today(state: dict) -> bool:
    return state.get("last_run_date") == date.today().isoformat()
