from fly_in.visualisation.visualizer import GraphVisualizer
from fly_in.parser.parser_map import MapData
from pathlib import Path
from fly_in.parser.parser_map import ParserMap

class Application:
    def __init__(self) -> None:
        pass

    def run(self) -> None:
        parser: ParserMap = ParserMap()

        map_file = Path("maps/hard/01_maze_nightmare.txt")
        map_data: MapData = parser.load_maps(map_file)

        graph = map_data.graph
        nb_drones = map_data.nb_drones

        print(f"Number of drones: {nb_drones}")
        print(f"Number of zones: {len(graph.zones)}")

        print(f"Start: {graph.start_zone.name}")
        print(f"End: {graph.end_zone.name}")    

        for name, connections in graph.adjacency.items():
            neighbors = [
                edge.get_other_zone(graph.get_zone(name)).name
                for edge in connections
            ]

            print(f"{name}: {neighbors}")
        
        visualizer = GraphVisualizer(graph)

        visualizer.draw(
            save_path=Path("output/maze.png"),
            show=True
        )