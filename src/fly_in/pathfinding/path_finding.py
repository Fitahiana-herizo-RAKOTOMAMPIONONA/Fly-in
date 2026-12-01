"""Use to resolve the pathfinding."""

import heapq
from fly_in.models.graph import Graph
from fly_in.models.path import Path
from fly_in.models.zone import Zone


class PathFinding:
    """Use to find the path from start to end."""
    def find_path_dikstra(self, graph: Graph) -> Path:
        """Resolve algorthm of More dijsktra."""
        list_zone_result: list[Zone] = []
        priority_count: int = 0
        total_cost: int = 0
        start = graph.start_zone
        heapq.heappush(list_zone_result, start)
        return Path(
            zones=list_zone_result,
            priority_count=priority_count,
            total_cost=total_cost
        )

