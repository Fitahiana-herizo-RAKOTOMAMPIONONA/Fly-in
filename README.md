*This project has been created as part of the 42 curriculum by hrakoto2.*

# Fly-in

## Description

**Fly-in** is an object-oriented Python drone routing simulator. Given a text file describing a network of connected zones (`start_hub`, `end_hub`, `hub`) with movement costs and capacity limits, the program routes a fleet of drones from the start zone to the destination zone in the fewest possible discrete simulation turns without violating any zone or link occupancy constraints.

Key features:
- Strict, line-aware map parser (`ParserMap`) validating syntax, drone limits, zone types (`normal`, `restricted`, `priority`, `blocked`), coordinates, and capacity metadata.
- Fully object-oriented graph and domain model (`Zone`, `Connection`, `Graph`, `Drone`, `MapData`, `Path`) with zero external graph libraries.
- Multi-drone conflict-free scheduling using **Space-Time Dijkstra** (`PathFinding` + `ReservationTable`).
- Turn-by-turn discrete simulator (`SimulationEngine`) producing standard subject-compliant output (`D<ID>-<zone>` and `D<ID>-<connection>`).
- Visual feedback through both ANSI-colored terminal output (`--color`) and an interactive Pygame animation (`--gui`).

## Instructions

### Requirements
- Python `>= 3.10` (configured for Python 3.13 with `uv`)
- Dependencies: `flake8`, `flake8-docstrings`, `mypy`, `pydantic`, `pygame`, `pytest`

### Installation
```bash
make install
```

### Execution
Run the simulation with the Pygame graphical interface (`maps/easy/01_linear_path.txt` by default):
```bash
make run
```

Run on a specific map:
```bash
make run MAP=maps/medium/03_priority_puzzle.txt
```

Run standard CLI output only (without `--gui`):
```bash
.venv/bin/python -m fly_in.main maps/easy/02_simple_fork.txt
```

Run with colored terminal output and summary metrics:
```bash
make visual MAP=maps/medium/03_priority_puzzle.txt
```

Run in debug mode (`pdb`), run linters, or clean caches:
```bash
make debug MAP=maps/easy/01_linear_path.txt
make lint
make clean
```

### CLI Flags
| Flag | Description |
| --- | --- |
| `map` | Optional positional path to the map file (defaults to `maps/easy/01_linear_path.txt`) |
| `--color` | Display ANSI-colored terminal turns and summary metrics |
| `--gui` | Open the interactive Pygame simulation viewer |
| `--stats` | Print secondary simulation metrics after standard output |

## Map Constraints & Error Handling

Every input map is strictly validated by `ParserMap` before the simulation starts. Invalid maps stop cleanly with a descriptive error message including the offending line number (`Line <N>: <reason>`).

### Map Limits & Rules
- **Number of drones (`nb_drones`)**: Must be the first non-comment declaration, and must be an integer between `1` and `20000` (`1 <= nb_drones <= 20000`).
- **Start and End hubs**: Exactly one `start_hub` and one `end_hub` are required. Their `max_drones` metadata (if provided) is ignored because both have unlimited capacity.
- **Zone names**: Must be unique and cannot contain dashes (`-`) or spaces.
- **Coordinates**: `x` and `y` must be valid integers.
- **Zone types**: Must be one of `normal` (1 turn), `restricted` (2 turns, mandatory arrival after transit), `priority` (1 turn, preferred on ties), or `blocked` (inaccessible).
- **Capacities**: `max_drones` (default `1`) and `max_link_capacity` (default `1`) must be strictly positive integers (`>= 1`).
- **Connections**: Must link two distinct, previously declared zones (`zone1-zone2`). Duplicate connections (`a-b` and `b-a`) and self-loops (`a-a`) are forbidden.

### Handled Map & Simulation Errors
| Error Case | Raised Exception / Output |
| --- | --- |
| Missing or unreadable map file | `FileNotFoundError` / `OSError` handled gracefully (`Error: ...`, exit code `1`) |
| Missing `nb_drones`, `nb_drones <= 0`, or `nb_drones > 20000` | `ValueError` (`Number of drones must be between 0 and 20.000` or invalid first declaration) |
| Missing or duplicate `start_hub` / `end_hub` | `ValueError` (`Missing start_hub`, `Start zone already defined`, etc.) |
| Dash (`-`) in zone name or duplicate zone name | `ValueError` with line number |
| Non-integer coordinates or malformed zone/connection syntax | `ValueError` with line number |
| Invalid metadata brackets (`[...]`), unknown key, duplicate key, or empty block | `ValueError` with line number |
| Invalid `zone=` value or non-positive capacity (`<= 0`) | `ValueError` with line number |
| Connection to an undeclared zone, self-loop (`a-a`), or duplicate edge (`a-b` / `b-a`) | `ValueError` with line number |
| No valid path from `start_hub` to `end_hub` (disconnected or fully blocked) | `ValueError` (`No valid path from start_hub to end_hub.`) |
| User interrupt (`Ctrl+C`) | Caught cleanly (`Interrupted By User`, exit code `1`) |

## Visual Representation & Controls

### 1. Colored Terminal Mode (`--color`)
`TerminalVisualizer` reads each zone's `color=...` metadata and formats every movement token with matching ANSI colors, prefixed by turn number and followed by secondary metrics (total turns, total moves, average turns per drone).

### 2. Pygame Graphical Mode (`--gui`)
`GraphVisualizer` renders the 2D coordinate layout of all zones (distinct shapes for `start_hub`, `end_hub`, `blocked`, and standard hubs), displays zone types and capacities, avoids overlapping zone labels, and animates each drone (`D1`, `D2`, ...) with its own color badge.

#### Interactive Controls (Buttons, Keyboard & Mouse)
| Control | Action |
| --- | --- |
| `Reset (R)` button (click) or `R` key | Reset the simulation back to `Turn 0` and replay from the beginning |
| `SPACE` | Play / Pause the animation |
| `RIGHT` arrow | Step forward one turn |
| `LEFT` arrow | Step backward one turn |
| `L` key | Cycle zone label mode (`Smart` / `Full` / `Minimal`) |
| `Mouse Wheel` | Zoom in / Zoom out on the map |
| `Left-Click + Drag` | Pan / Move around the map |
| `V` key | Reset camera zoom and pan to default view |
| `Left-Click` on a drone badge (`D1`, `D2`, ...) | Highlight / unhighlight that drone and its current connection |
| `Mouse Hover` over a zone | Show a detailed tooltip (name, type, coordinates, capacity, drones present) |
| `ESC` or window close button | Quit the graphical viewer |

## Algorithm Choices & Implementation Strategy

### Space-Time Dijkstra with a Reservation Table
To keep the routing logic both easy to reason about and effective under tight capacity bottlenecks, the solver extends classic Dijkstra's algorithm into time:

1. **State Representation**: Instead of searching over `(zone)` alone, each search state is `(zone_name, turn)`.
2. **Prioritized Planning**: Drones are scheduled sequentially (`D1`, `D2`, ..., `Dn`). After finding the optimal schedule for a drone, every zone and connection it uses at each turn is recorded in a shared `ReservationTable`.
3. **Transition Rules**:
   - **Wait in place** (`(u, t) -> (u, t + 1)`): allowed if zone `u` has remaining capacity at turn `t + 1`. Waiting does not grant extra priority score.
   - **Move to a `normal` or `priority` zone** (`(u, t) -> (v, t + 1)`): requires free capacity on the connection at `t + 1` and on zone `v` at `t + 1`.
   - **Move to a `restricted` zone** (`(u, t) -> (v, t + 2)`): occupies the connection in transit at `t + 1` (`D<ID>-<connection>`) and arrives at zone `v` at `t + 2` (`D<ID>-<zone>`), preventing illegal waiting mid-flight.
   - **`blocked` zones** are never entered.
4. **Priority Tie-Breaking**: The min-heap orders states by `(turn, -priority_count, uid, zone_name)`. Minimizing `turn` guarantees the fewest simulation turns, while maximizing `priority_count` prefers `priority` zones whenever two paths arrive in the same number of turns.
5. **Same-Turn Departure Liberation**: Because `zone_usage[(zone, t + 1)]` only counts drones occupying `zone` at the end of turn `t + 1`, a drone leaving a zone frees its slot immediately for an incoming drone on that same turn.

### Complexity
Let $V$ be the number of zones, $E$ the number of connections, $D$ the number of drones, and $T$ the turn horizon (`max_turns`):
- **Time complexity**: $\mathcal{O}(D \cdot (V + E) \cdot T \log(V \cdot T))$ in the worst case. In practice on the project maps ($V \le 40, D \le 15, T \le 30$), all mandatory maps solve in a few milliseconds.
- **Space complexity**: $\mathcal{O}((V + E) \cdot T)$ for the reservation table and parent pointers per drone search.

### Benchmark Results
| Map | Drones | Turns Achieved | Subject Target |
| --- | --- | --- | --- |
| `easy/01_linear_path.txt` | 2 | 4 | $\le 6$ |
| `easy/02_simple_fork.txt` | 4 | 4 | $\le 8$ |
| `easy/03_basic_capacity.txt` | 4 | 4 | $\le 6$ |
| `medium/01_dead_end_trap.txt` | 5 | 8 | $\le 12$ |
| `medium/02_circular_loop.txt` | 6 | 10 | $\le 15$ |
| `medium/03_priority_puzzle.txt` | 5 | 6 | $\le 12$ |
| `hard/01_maze_nightmare.txt` | 8 | 13 | $\le 30$ |
| `hard/02_capacity_hell.txt` | 12 | 16 | $\le 35$ |
| `hard/03_ultimate_challenge.txt` | 15 | 26 | $\le 45$ |

## Example Input & Output

### Input (`maps/easy/02_simple_fork.txt`)
```text
nb_drones: 4

start_hub: start 0 0 [color=green]
hub: junction 1 0 [color=yellow max_drones=2]
hub: path_a 2 1 [color=blue]
hub: path_b 2 -1 [color=blue]
end_hub: goal 3 0 [color=red]

connection: start-junction [max_link_capacity=2]
connection: junction-path_a
connection: junction-path_b
connection: path_a-goal
connection: path_b-goal
```

### Output (`.venv/bin/python -m fly_in.main maps/easy/02_simple_fork.txt`)
```text
D1-junction D2-junction
D1-path_a D2-path_b D3-junction D4-junction
D1-goal D2-goal D3-path_a D4-path_b
D3-goal D4-goal
```

## Resources

- [Dijkstra's Algorithm — Wikipedia](https://en.wikipedia.org/wiki/Dijkstra%27s_algorithm)
- [Python `heapq` Documentation](https://docs.python.org/3/library/heapq.html)
- [Multi-Agent Path Finding (MAPF) Overview](https://en.wikipedia.org/wiki/Multi-agent_pathfinding)
- [mypy Documentation](https://mypy.readthedocs.io/) and [flake8 Documentation](https://flake8.pycqa.org/)

### AI Usage
AI assistance was used during this project for:
- Structuring the project roadmap and organizing the object-oriented module layout (`models`, `parser`, `pathfinding`, `simulation`, `visualisation`).
- Resolving Python typing and circular import issues (`TYPE_CHECKING` / `from __future__ import annotations`).
- Designing the Space-Time Dijkstra reservation logic (`ReservationTable` and `TurnStep` modeling) and drafting unit tests to verify capacity and restricted-zone invariants.
