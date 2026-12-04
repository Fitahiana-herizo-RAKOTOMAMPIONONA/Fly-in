
"""Pathfinding algorithms for the drone routing system."""

import heapq
from itertools import count

from fly_in.models.graph import Graph
from fly_in.models.path import Path
from fly_in.models.zone import Zone, ZoneType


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

    def view_path(self, path: Path):
        """Use to view path in terminal."""
        print(" ========================================= ")
        for i in path.zones:
            print(f"  {i.name}   ==>    ", end="")
        print(" ========================================= ")