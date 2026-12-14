"""Discrete turn-by-turn simulation engine for drone routing."""

from __future__ import annotations

from fly_in.utils import Console
from dataclasses import dataclass, field

from fly_in.models.connection import Connection
from fly_in.models.drone import Drone
from fly_in.models.graph import Graph
from fly_in.models.map import MapData
from fly_in.models.zone import Zone
from fly_in.pathfinding.path_finding import (
    PathFinding,
    ReservationTable,
    TurnStep,
)


@dataclass(frozen=True)
class DroneMove:
    """Represent a single drone movement during one simulation turn."""

    drone_id: int
    label: str
    target_zone: Zone | None = None
    connection: Connection | None = None
    in_transit: bool = False

    def format_token(self) -> str:
        """Format this movement according to the subject specification."""
        return f"D{self.drone_id}-{self.label}"


@dataclass(frozen=True)
class DroneSnapshot:
    """Represent a drone's visual state at the end of a turn."""

    x: float
    y: float
    status: str
    location: str


@dataclass(frozen=True)
class TurnRecord:
    """Represent all movements and drone states for one simulation turn."""

    turn: int
    moves: list[DroneMove]
    drone_positions: dict[int, tuple[float, float]]
    drone_states: dict[int, DroneSnapshot] = field(default_factory=dict)

    def format_line(self) -> str:
        """Format all movements of this turn as a space-separated line."""
        return " ".join(move.format_token() for move in self.moves)


@dataclass
class SimulationResult:
    """Store the complete simulation timeline and summary metrics."""

    turns: list[TurnRecord]
    total_turns: int
    total_moves: int
    average_turns_per_drone: float


class SimulationEngine:
    """Plan drone paths and execute the turn-by-turn simulation."""

    def __init__(self, map_data: MapData) -> None:
        """Initialize the engine with parsed map data."""
        self.map_data = map_data
        self.graph: Graph = map_data.graph
        self.pathfinder = PathFinding()

    def _create_drones(self, start_zone: Zone, end_zone: Zone) -> list[Drone]:
        """Create all drones positioned at the starting hub."""
        return [
            Drone(
                id=drone_id,
                current_zone=start_zone,
                destination=end_zone,
            )
            for drone_id in range(1, self.map_data.nb_drones + 1)
        ]

    def _plan_all_drones(
        self,
        drones: list[Drone],
    ) -> dict[int, list[TurnStep]]:
        """Plan collision-free space-time paths for all drones."""
        static_path = self.pathfinder.find_path_dijkstra(self.graph)
        if not static_path.zones:
            raise ValueError("No valid path from start_hub to end_hub.")

        max_turns = (
            len(self.graph.zones) * 2
            + len(drones) * 4
            + 20
        )
        reservations = ReservationTable()
        plans: dict[int, list[TurnStep]] = {}

        for drone in drones:
            steps = self.pathfinder.find_space_time_path(
                graph=self.graph,
                reservations=reservations,
                max_turns=max_turns,
            )
            if not steps:
                raise ValueError(
                    f"Unable to schedule path for drone D{drone.id}."
                )
            reservations.reserve_steps(steps)
            plans[drone.id] = steps

        return plans

    def _update_drone_for_step(
        self,
        drone: Drone,
        step: TurnStep,
    ) -> DroneMove | None:
        """Apply one TurnStep to a drone and return its move if it moved."""
        if step.in_transit and step.connection is not None:
            drone.enter_transit(step.connection)
            return DroneMove(
                drone_id=drone.id,
                label=step.connection.name,
                connection=step.connection,
                in_transit=True,
            )

        if step.zone is not None:
            if not step.moved:
                drone.wait()
                return None

            drone.move_to(step.zone)
            if step.zone == drone.destination:
                drone.deliver()
            return DroneMove(
                drone_id=drone.id,
                label=step.zone.name,
                target_zone=step.zone,
            )

        return None

    def _get_drone_coords(self, drone: Drone) -> tuple[float, float]:
        """Compute current (x, y) display coordinates for a drone."""
        if drone.current_connection is not None:
            a = drone.current_connection.zone_a
            b = drone.current_connection.zone_b
            return ((a.x + b.x) / 2.0, (a.y + b.y) / 2.0)
        return (float(drone.current_zone.x), float(drone.current_zone.y))

    def run(self) -> SimulationResult:
        """Execute the full simulation until all drones are delivered."""
        start_zone = self.graph.start_zone
        end_zone = self.graph.end_zone

        if start_zone is None or end_zone is None:
            raise ValueError("Start or end zone is not defined.")

        drones = self._create_drones(start_zone, end_zone)
        plans = self._plan_all_drones(drones)

        total_turns = max((len(steps) for steps in plans.values()), default=0)
        records: list[TurnRecord] = []
        total_moves = 0

        for turn in range(1, total_turns + 1):
            moves: list[DroneMove] = []
            positions: dict[int, tuple[float, float]] = {}
            states: dict[int, DroneSnapshot] = {}
            Console.warn(f"Turn : {turn}")
            Console.debug(self.graph.zones)
            Console.debug(self.graph.adjacency)
            for drone in drones:
                steps = plans[drone.id]
                if turn <= len(steps):
                    step = steps[turn - 1]
                    move = self._update_drone_for_step(drone, step)
                    if move is not None:
                        moves.append(move)
                        total_moves += 1

                coords = self._get_drone_coords(drone)
                if not drone.is_delivered:
                    positions[drone.id] = coords

                location = (
                    drone.current_connection.name
                    if drone.current_connection is not None
                    else drone.current_zone.name
                )
                states[drone.id] = DroneSnapshot(
                    x=coords[0],
                    y=coords[1],
                    status=drone.status.value,
                    location=location,
                )

            records.append(
                TurnRecord(
                    turn=turn,
                    moves=moves,
                    drone_positions=positions,
                    drone_states=states,
                )
            )

        avg_turns = (
            sum(drone.turns_elapsed for drone in drones) / len(drones)
            if drones
            else 0.0
        )

        return SimulationResult(
            turns=records,
            total_turns=total_turns,
            total_moves=total_moves,
            average_turns_per_drone=avg_turns,
        )
