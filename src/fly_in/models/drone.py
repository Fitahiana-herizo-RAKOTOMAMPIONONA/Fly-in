"""Use to represent the drone and all dependency."""

from __future__ import annotations
from dataclasses import dataclass, field
from enum import Enum
from typing import TYPE_CHECKING
if TYPE_CHECKING:
    # from .connection import Connection
    from .zone import Zone


class DroneStatus(Enum):
    """Represent the possible states of a drone."""

    WAITING = "waiting"
    MOVING = "moving"
    IN_TRANSIT = "in_transit"
    DELIVERED = "delivered"


@dataclass
class Drone:
    """Represent a drone moving through the graph."""

    id: int
    current_zone: "Zone"
    destination: "Zone"

    status: DroneStatus = DroneStatus.WAITING

    path: list["Zone"] = field(default_factory=list)
    path_index: int = 0

    turns_elapsed: int = 0

    def move_to(self, zone: "Zone") -> None:
        """Update the drone's current position."""
        self.current_zone = zone
        self.status = DroneStatus.MOVING
        self.turns_elapsed += 1

    def wait(self) -> None:
        """Keep the drone in its current zone."""
        self.status = DroneStatus.WAITING
        self.turns_elapsed += 1

    def deliver(self) -> None:
        """Mark the drone as delivered."""
        self.status = DroneStatus.DELIVERED

    @property
    def is_delivered(self) -> bool:
        """Check whether the drone reached its destination."""
        return self.status == DroneStatus.DELIVERED

    @property
    def next_zone(self) -> "Zone | None":
        """Return the next zone in the planned path."""
        if self.path_index >= len(self.path):
            return None

        return self.path[self.path_index]
