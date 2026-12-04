"""Invoice numbers that go up by one, kept in a small JSON file.

    {"prefix": "INV-", "next": 7, "padding": 4}  ->  INV-0007

The counter file lives with the invoices, so the numbers survive a restart and
the user can see (and edit) the sequence.
"""

from __future__ import annotations

import json
from pathlib import Path

DEFAULT_STATE = {"prefix": "INV-", "next": 1, "padding": 4}


def load_state(path: str | Path) -> dict:
    path = Path(path)
    if not path.exists():
        return dict(DEFAULT_STATE)
    try:
        state = json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError:
        raise ValueError(f"{path} is not valid JSON") from None
    merged = dict(DEFAULT_STATE)
    merged.update({k: state[k] for k in DEFAULT_STATE if k in state})
    return merged


def format_number(state: dict) -> str:
    return f"{state['prefix']}{int(state['next']):0{int(state['padding'])}d}"


def next_number(path: str | Path) -> tuple[str, dict]:
    """Return the next number and the state that should be saved after use."""
    state = load_state(path)
    number = format_number(state)
    state["next"] = int(state["next"]) + 1
    return number, state


def save_state(path: str | Path, state: dict) -> None:
    Path(path).write_text(json.dumps(state, indent=2), encoding="utf-8")


def reserve(path: str | Path, requested: str = "") -> str:
    """Use the requested number if given, otherwise the next one; keep the counter ahead."""
    path = Path(path)
    state = load_state(path)
    if requested:
        number = requested
        try:
            trailing = int("".join(ch for ch in requested if ch.isdigit()) or 0)
        except ValueError:
            trailing = 0
        if trailing >= int(state["next"]):
            state["next"] = trailing + 1
        save_state(path, state)
        return number
    number, updated = next_number(path)
    save_state(path, updated)
    return number
