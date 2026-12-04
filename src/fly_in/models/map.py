"""Represent the map in general."""

from dataclasses import dataclass
from fly_in.models import Graph


@dataclass
class MapData:
    """Store parsed map information."""

    nb_drones: int
    graph: Graph
    nb_connection: int
