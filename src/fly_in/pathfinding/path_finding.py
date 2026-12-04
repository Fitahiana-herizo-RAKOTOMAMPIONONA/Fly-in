"""Pathfinding algorithms for the drone routing system."""

from dataclasses import dataclass
import heapq
from itertools import count
from typing import Optional

from fly_in.models.connection import Connection
from fly_in.models.graph import Graph
from fly_in.models.path import Path
from fly_in.models.zone import Zone, ZoneType


@dataclass(frozen=True)
class TurnStep:
    """Represent a drone's planned state for one simulation turn."""

    turn: int
    zone: Optional[Zone] = None
    connection: Optional[Connection] = None
    in_transit: bool = False
    moved: bool = False


class ReservationTable:
    """Track zone and connection occupancy across simulation turns."""

    def __init__(self) -> None:
        """Initialize empty reservation counters."""
        self._zone_usage: dict[tuple[str, int], int] = {}
        self._link_usage: dict[tuple[tuple[str, str], int], int] = {}

    def can_enter_zone(self, zone: Zone, turn: int) -> bool:
        """Check whether a zone can hold another drone at a given turn."""
        used = self._zone_usage.get((zone.name, turn), 0)
        return used < zone.capacity

    def can_use_link(self, connection: Connection, turn: int) -> bool:
        """Check whether a connection has capacity at a given turn."""
        used = self._link_usage.get((connection.edge_key, turn), 0)
        return used < connection.max_link_capacity

    def reserve_zone(self, zone: Zone, turn: int) -> None:
        """Reserve one zone slot at the given turn."""
        if zone.is_start or zone.is_end:
            return
        key = (zone.name, turn)
        self._zone_usage[key] = self._zone_usage.get(key, 0) + 1

    def reserve_link(self, connection: Connection, turn: int) -> None:
        """Reserve one connection slot at the given turn."""
        key = (connection.edge_key, turn)
        self._link_usage[key] = self._link_usage.get(key, 0) + 1

    def reserve_steps(self, steps: list[TurnStep]) -> None:
        """Reserve all zones and connections used along a planned path."""
        for step in steps:
            if step.connection is not None:
                self.reserve_link(step.connection, step.turn)
            if step.zone is not None:
                self.reserve_zone(step.zone, step.turn)


class PathFinding:
    """Find optimal paths in the graph."""

    def find_path_dijkstra(self, graph: Graph) -> Path:
        """
        Find the shortest path using Dijkstra's algorithm.

        Priority zones are preferred when paths have equal costs.

        Args:
            graph: Graph containing the start and end zones.

        Returns:
            The shortest Path.

        Raises:
            ValueError: If the start or end zone is undefined.
        """
        start = graph.start_zone
        end = graph.end_zone

        if start is None or end is None:
            raise ValueError("Start or end zone is not defined.")

        # Priority queue:
        # (total_cost, -priority_count, unique_id, zone_name)
        queue: list[tuple[int, int, int, str]] = []

        unique_id = count()

        # Best known score for each zone
        distances: dict[str, tuple[int, int]] = {
            start.name: (
                0,
                1 if start.zone_type == ZoneType.PRIORITY else 0
            )
        }

        # Previous zone for path reconstruction
        predecessors: dict[str, str] = {}

        heapq.heappush(
            queue,
            (
                0,
                -distances[start.name][1],
                next(unique_id),
                start.name
            )
        )

        while queue:
            current_cost, negative_priority, _, current_name = (
                heapq.heappop(queue)
            )

            current_priority = -negative_priority

            # Ignore outdated heap entries
            if distances.get(current_name) != (
                current_cost,
                current_priority
            ):
                continue

            # Destination reached
            if current_name == end.name:
                break

            current_zone = graph.get_zone(current_name)

            # Explore adjacent connections
            for connection in graph.get_connections(current_name):

                neighbor = connection.get_other_zone(current_zone)

                # Ignore inaccessible zones
                if not neighbor.zone_type.is_accessible:
                    continue

                new_cost = (
                    current_cost + neighbor.zone_type.movement_cost
                )

                new_priority = (
                    current_priority
                    + (
                        1
                        if neighbor.zone_type == ZoneType.PRIORITY
                        else 0
                    )
                )

                new_score = (new_cost, new_priority)
                old_score = distances.get(neighbor.name)

                # Lower cost first, then more priority zones
                if old_score is None or (
                    new_cost < old_score[0]
                    or (
                        new_cost == old_score[0]
                        and new_priority > old_score[1]
                    )
                ):
                    distances[neighbor.name] = new_score
                    predecessors[neighbor.name] = current_name

                    heapq.heappush(
                        queue,
                        (
                            new_cost,
                            -new_priority,
                            next(unique_id),
                            neighbor.name
                        )
                    )

        # No path found
        if end.name not in distances:
            return Path(
                zones=[],
                total_cost=0,
                priority_count=0
            )

        # Reconstruct path from end to start
        path_zones: list[Zone] = []
        current_name = end.name

        while True:
            path_zones.append(graph.get_zone(current_name))

            if current_name == start.name:
                break

            current_name = predecessors[current_name]

        path_zones.reverse()

        total_cost, priority_count = distances[end.name]

        return Path(
            zones=path_zones,
            total_cost=total_cost,
            priority_count=priority_count
        )

    def find_space_time_path(
        self,
        graph: Graph,
        reservations: ReservationTable,
        max_turns: int,
    ) -> list[TurnStep]:
        """
        Find an earliest-arrival path avoiding occupied zones and links.

        Args:
            graph: Graph containing start and end zones.
            reservations: Shared reservation table of already planned drones.
            max_turns: Maximum simulation turn horizon to search.

        Returns:
            Ordered list of TurnStep objects from turn 1 until arrival.
        """
        start = graph.start_zone
        end = graph.end_zone

        if start is None or end is None:
            raise ValueError("Start or end zone is not defined.")

        # Priority queue: (turn, -priority_count, unique_id, zone_name)
        queue: list[tuple[int, int, int, str]] = []
        unique_id = count()
        start_priority = 1 if start.zone_type == ZoneType.PRIORITY else 0

        best_priority: dict[tuple[str, int], int] = {
            (start.name, 0): start_priority
        }
        parents: dict[
            tuple[str, int],
            tuple[tuple[str, int], list[TurnStep]],
        ] = {}

        heapq.heappush(
            queue, (0, -start_priority, next(unique_id), start.name)
        )
        goal_state: Optional[tuple[str, int]] = None

        while queue:
            turn, neg_priority, _, current_name = heapq.heappop(queue)
            priority = -neg_priority
            state = (current_name, turn)

            if best_priority.get(state) != priority:
                continue

            if current_name == end.name:
                goal_state = state
                break

            if turn >= max_turns:
                continue

            current_zone = graph.get_zone(current_name)

            # Option 1: wait in place for one turn
            next_turn = turn + 1
            if reservations.can_enter_zone(current_zone, next_turn):
                wait_state = (current_name, next_turn)
                old_p = best_priority.get(wait_state)
                if old_p is None or priority > old_p:
                    best_priority[wait_state] = priority
                    parents[wait_state] = (
                        state,
                        [
                            TurnStep(
                                turn=next_turn,
                                zone=current_zone,
                                moved=False,
                            )
                        ],
                    )
                    heapq.heappush(
                        queue,
                        (next_turn, -priority, next(unique_id), current_name),
                    )

            # Option 2: move to an adjacent accessible zone
            for connection in graph.get_connections(current_name):
                neighbor = connection.get_other_zone(current_zone)
                if not neighbor.zone_type.is_accessible:
                    continue

                cost = neighbor.zone_type.movement_cost
                arrival_turn = turn + cost
                if arrival_turn > max_turns:
                    continue

                if not reservations.can_use_link(connection, turn + 1):
                    continue
                if not reservations.can_enter_zone(neighbor, arrival_turn):
                    continue

                new_priority = priority + (
                    1 if neighbor.zone_type == ZoneType.PRIORITY else 0
                )
                next_state = (neighbor.name, arrival_turn)
                old_p = best_priority.get(next_state)

                if old_p is None or new_priority > old_p:
                    best_priority[next_state] = new_priority
                    if cost == 2:
                        steps = [
                            TurnStep(
                                turn=turn + 1,
                                connection=connection,
                                in_transit=True,
                                moved=True,
                            ),
                            TurnStep(
                                turn=arrival_turn,
                                zone=neighbor,
                                moved=True,
                            ),
                        ]
                    else:
                        steps = [
                            TurnStep(
                                turn=arrival_turn,
                                zone=neighbor,
                                connection=connection,
                                moved=True,
                            )
                        ]
                    parents[next_state] = (state, steps)
                    heapq.heappush(
                        queue,
                        (
                            arrival_turn,
                            -new_priority,
                            next(unique_id),
                            neighbor.name,
                        ),
                    )

        if goal_state is None:
            return []

        planned_steps: list[TurnStep] = []
        cursor = goal_state
        while cursor != (start.name, 0):
            prev_state, transition_steps = parents[cursor]
            planned_steps.extend(reversed(transition_steps))
            cursor = prev_state

        planned_steps.reverse()
        return planned_steps

    def view_path(self, path: Path) -> None:
        """Print a path summary in the terminal."""
        print(" ========================================= ")

        for zone in path.zones:
            print(f"  {zone.name}   ==>    ", end="")
        print(" ========================================= ")
