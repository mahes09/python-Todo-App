from __future__ import annotations

from dataclasses import dataclass


@dataclass
class TodoItem:
    title: str
    done: bool = False