"""Represent the graph."""
from dataclasses import dataclass, field

from .zone import Zone
from .connection import Connection


@dataclass
class Graph:
    """Represent an undirected graph of zones."""

    zones: dict[str, Zone] = field(default_factory=dict)
    connections: list[Connection] = field(default_factory=list)
    adjacency: dict[str, list[Connection]] = field(
        default_factory=dict
    )

    start_zone: Zone | None = None
    end_zone: Zone | None = None

    def add_zone(self, zone: Zone) -> None:
        """Add a zone to the graph."""
        if zone.name in self.zones:
            raise ValueError(f"Zone already exists: {zone.name}")

        self.zones[zone.name] = zone
        self.adjacency[zone.name] = []

        if zone.is_start:
            if self.start_zone is not None:
                raise ValueError("Start zone already defined.")
            self.start_zone = zone

        if zone.is_end:
            if self.end_zone is not None:
                raise ValueError("End zone already defined.")
            self.end_zone = zone

    def add_connection(self, connection: Connection) -> None:
        """Add a bidirectional connection."""
        a = connection.zone_a.name
        b = connection.zone_b.name

        if a not in self.zones or b not in self.zones:
            raise ValueError("Connection references unknown zones.")

        if any(
            edge.get_other_zone(self.zones[a]).name == b
            for edge in self.adjacency[a]
        ):
            raise ValueError("Connection already exists.")

        self.adjacency[a].append(connection)
        self.adjacency[b].append(connection)
        self.connections.append(connection)

    def get_zone(self, name: str) -> Zone:
        """Retrieve a zone by name."""
        if name not in self.zones:
            raise KeyError(f"Unknown zone: {name}")

        return self.zones[name]

    def get_connections(self, zone_name: str) -> list[Connection]:
        """Return connections of a zone."""
        if zone_name not in self.adjacency:
            raise KeyError(f"Unknown zone: {zone_name}")

        return self.adjacency[zone_name]
