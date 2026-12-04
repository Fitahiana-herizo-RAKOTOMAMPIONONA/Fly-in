"""Runner Application."""

from fly_in.visualisation.visualizer import GraphVisualizer
from fly_in.parser.parser_map import MapData
from pathlib import Path
from fly_in.parser.parser_map import ParserMap
from fly_in.pathfinding import PathFinding


class Application:
    """Main class for applcation."""

    def run(self, map_file: Path) -> None:
        """Use to run the application."""
        parser: ParserMap = ParserMap()
        map_data: MapData = parser.load_maps(map_file)

        graph = map_data.graph
        nb_drones = map_data.nb_drones

        print(f"Number of drones: {nb_drones}")
        print(f"Number of zones: {len(graph.zones)}")
        print(f"Number of Connection: {(map_data.nb_connection)}")
        if graph.start_zone is not None and graph.end_zone is not None:
            print(f"Start: {graph.start_zone.name}")
            print(f"End: {graph.end_zone.name}")

        for name, connections in graph.adjacency.items():
            neighbors = [
                edge.get_other_zone(graph.get_zone(name)).name
                for edge in connections
            ]

            print(f"{name}: {neighbors}")

        visualizer = GraphVisualizer(graph)
        pathfinding = PathFinding()
        print(pathfinding.view_path(pathfinding.find_path_dijkstra(graph=graph)))
        visualizer.draw(save_path=Path("output/maze.png"), show=True)
