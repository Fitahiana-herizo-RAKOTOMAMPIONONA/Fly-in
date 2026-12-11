"""Runner Application."""

from pathlib import Path

from fly_in.models.map import MapData
from fly_in.parser.parser_map import ParserMap
from fly_in.simulation.engine import SimulationEngine, SimulationResult
from fly_in.utils.log import Console
from fly_in.visualisation.terminal import TerminalVisualizer


class Application:
    """Main class for the Fly-in application."""

    def run(
        self,
        map_file: Path,
        color: bool = False,
        gui: bool = False,
        stats: bool = False,
    ) -> SimulationResult:
        """Load the map, run the simulation, and display the output."""
        parser = ParserMap()
        map_data: MapData = parser.load_maps(map_file)

        engine = SimulationEngine(map_data)
        result = engine.run()

        if color:
            TerminalVisualizer(map_data.graph).render(result)
        else:
            for record in result.turns:
                line = record.format_line()
                if line:
                    Console.log(line)
        if stats and not color:
            Console.log(
                f"# Turns: {result.total_turns} | "
                f"Moves: {result.total_moves} | "
                f"Avg turns/drone: {result.average_turns_per_drone:.2f}"
            )

        if gui:
            from fly_in.visualisation.visualizer import GraphVisualizer

            GraphVisualizer(map_data.graph).animate(result)

        return result
