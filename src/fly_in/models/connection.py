"""Use to represent the Connection of the area."""


from __future__ import annotations
from dataclasses import dataclass, field
from typing import TYPE_CHECKING
from .zone import Zone
if TYPE_CHECKING:
    from .drone import Drone


@dataclass
class Connection:
    """Represent a bidirectional connection between two zones."""

    zone_a: Zone
    zone_b: Zone
    max_link_capacity: int = 1

    drones_in_transit: list["Drone"] = field(
        default_factory=list
    )

    def get_other_zone(self, zone: Zone) -> Zone:
        """Return the opposite zone."""
        if zone is self.zone_a:
            return self.zone_b

        if zone is self.zone_b:
            return self.zone_a

        raise ValueError("Zone does not belong to this connection.")

    @property
    def remaining_capacity(self) -> int:
        """Return available connection capacity."""
        return self.max_link_capacity - len(self.drones_in_transit)
