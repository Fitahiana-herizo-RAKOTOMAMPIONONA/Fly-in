"""Terminal ANSI colored visualizer for simulation output."""

from __future__ import annotations

from typing import TYPE_CHECKING

from fly_in.models.color import ZoneColor
from fly_in.models.graph import Graph

if TYPE_CHECKING:
    from fly_in.simulation.engine import DroneMove, SimulationResult


class TerminalVisualizer:
    """Format simulation turns with ANSI colors based on Pydantic colors."""

    RESET = "\033[0m"
    BOLD = "\033[1m"
    DIM = "\033[2m"

    def __init__(self, graph: Graph) -> None:
        """Initialize the terminal visualizer with the map graph."""
        self.graph = graph

    def _color_for_move(self, move: DroneMove) -> str:
        """Select an ANSI color escape sequence for a drone movement."""
        zone = move.target_zone
        if zone is None and move.connection is not None:
            zone = move.connection.zone_b

        if zone is None:
            return ""

        zone_color = zone.color
        if zone_color is None:
            zone_color = ZoneColor.from_value(
                None, default=zone.zone_type.default_color
            )
        return zone_color.ansi_fg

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
