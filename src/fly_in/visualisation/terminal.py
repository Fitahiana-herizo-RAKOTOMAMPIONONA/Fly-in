"""Terminal ANSI colored visualizer for simulation output."""

from __future__ import annotations

from fly_in.models.graph import Graph
from fly_in.simulation.engine import DroneMove, SimulationResult


class TerminalVisualizer:
    """Format simulation turns with ANSI colors based on zone metadata."""

    RESET = "\033[0m"
    BOLD = "\033[1m"
    DIM = "\033[2m"

    COLOR_CODES: dict[str, str] = {
        "black": "\033[30m",
        "red": "\033[31m",
        "green": "\033[32m",
        "yellow": "\033[33m",
        "blue": "\033[34m",
        "magenta": "\033[35m",
        "purple": "\033[35m",
        "violet": "\033[35m",
        "cyan": "\033[36m",
        "white": "\033[37m",
        "gray": "\033[90m",
        "grey": "\033[90m",
        "orange": "\033[33m",
        "gold": "\033[93m",
        "lime": "\033[92m",
        "crimson": "\033[91m",
        "darkred": "\033[31m",
        "maroon": "\033[31m",
        "brown": "\033[33m",
        "rainbow": "\033[96m",
    }

    def __init__(self, graph: Graph) -> None:
        """Initialize the terminal visualizer with the map graph."""
        self.graph = graph

    def _color_for_move(self, move: DroneMove) -> str:
        """Select an ANSI color code for a drone movement."""
        color_name: str | None = None
        if move.target_zone is not None:
            color_name = move.target_zone.color
        elif move.connection is not None:
            color_name = move.connection.zone_b.color

        if color_name is None:
            return ""
        return self.COLOR_CODES.get(color_name.lower(), "\033[36m")

    def format_move(self, move: DroneMove) -> str:
        """Return a colored movement token for terminal display."""
        token = move.format_token()
        ansi = self._color_for_move(move)
        if not ansi:
            return token
        return f"{ansi}{token}{self.RESET}"

    def render(self, result: SimulationResult) -> None:
        """Print colored simulation turns and summary metrics."""
        print(f"{self.BOLD}=== Fly-in Simulation ==={self.RESET}")
        for record in result.turns:
            tokens = " ".join(
                self.format_move(move) for move in record.moves
            )
            print(f"{self.DIM}Turn {record.turn:02d}:{self.RESET} {tokens}")

        print(
            f"\n{self.BOLD}Summary:{self.RESET} "
            f"{result.total_turns} turns | "
            f"{result.total_moves} moves | "
            f"avg {result.average_turns_per_drone:.2f} turns/drone"
        )
