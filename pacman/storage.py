"""Loads and saves high scores and settings in save.json.

Anything missing or damaged in the file falls back to a default, so a bad save
can never stop the game from starting.
"""

import json
import os
from pathlib import Path
from typing import NamedTuple

from .rules import DIFFICULTIES

SAVE_FILE = Path(__file__).parent.parent / "save.json"


class Save(NamedTuple):
    high_scores: dict
    sound: bool = True
    difficulty: str = "normal"


def _score(value):
    return value if type(value) is int and value > 0 else 0


def load(path=None):
    try:
        data = json.loads((path or SAVE_FILE).read_text())
    except (OSError, ValueError, RecursionError):
        data = {}
    if not isinstance(data, dict):
        data = {}
    scores = data.get("high_scores")
    if not isinstance(scores, dict):
        scores = {"normal": data.get("high_score")}  # format used before difficulties
    sound, difficulty = data.get("sound"), data.get("difficulty")
    return Save(
        {name: _score(scores.get(name)) for name in DIFFICULTIES},
        sound if isinstance(sound, bool) else True,
        difficulty if isinstance(difficulty, str) and difficulty in DIFFICULTIES else "normal",
    )


def save(state, path=None):
    path = path or SAVE_FILE
    on_disk = load(path).high_scores  # another open window may have done better
    best = {name: max(state.high_scores[name], on_disk[name]) for name in DIFFICULTIES}
    temp = path.with_suffix(".tmp")
    try:
        temp.write_text(json.dumps(state._replace(high_scores=best)._asdict()))
        os.replace(temp, path)  # all or nothing, so a crash cannot leave half a file
    except OSError:
        pass  # a read-only folder should not stop the game
