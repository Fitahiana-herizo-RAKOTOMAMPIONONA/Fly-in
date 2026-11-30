"""Use to represent the zone."""

from __future__ import annotations
from dataclasses import dataclass, field
from enum import Enum
from typing import TYPE_CHECKING, Optional
if TYPE_CHECKING:
    from .drone import Drone


class ZoneType(Enum):
    """Represent the different types of zones."""

    NORMAL = "normal"
    RESTRICTED = "restricted"
    PRIORITY = "priority"
    BLOCKED = "blocked"

    @property
    def movement_cost(self) -> int:
        """Return the movement cost of the zone."""
        if self == ZoneType.RESTRICTED:
            return 2
        elif self == ZoneType.BLOCKED:
            return 0
        return 1

    @property
    def is_accessible(self) -> bool:
        """Check whether the zone can be accessed."""
        return self != ZoneType.BLOCKED


@dataclass
class Zone:
    """Represent a zone in the graph."""

    name: str
    x: int
    y: int
    zone_type: ZoneType = ZoneType.NORMAL
    color: Optional[str] = None
    max_drones: int = 1
    is_start: bool = False
    is_end: bool = False

    drones: list["Drone"] = field(default_factory=list)

    @property
    def capacity(self) -> float:
        """Return the maximum zone capacity."""
        if self.is_start or self.is_end:
            return float("inf")
        return self.max_drones

    @property
    def remaining_capacity(self) -> float:
        """Return available capacity."""
        return self.capacity - len(self.drones)
