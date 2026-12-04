"""Use to represent the path."""

from dataclasses import dataclass

from .zone import Zone


@dataclass
class Path:
    """Represents a path through the graph."""

    zones: list[Zone]
    total_cost: int
    priority_count: int
