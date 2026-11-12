from fly_in.parser.parser_map import MapData
from pathlib import Path
from fly_in.parser.parser_map import ParserMap

class Application:
    def __init__(self) -> None:
        pass

    def run(self) -> None:
        parser: ParserMap = ParserMap()

        map_file = Path("maps/easy/01_linear_path.txt")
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