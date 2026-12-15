"""Use to parse the Map."""

from fly_in.models.map import MapData
import re
from pathlib import Path
from fly_in.models.graph import Graph
from fly_in.models import Connection, Zone, ZoneColor, ZoneType


class ParserMap:
    """Parse a Fly-in map file and build its graph."""

    def load_maps(self, path: Path) -> MapData:
        """
        Read a map file and construct its graph.

        Args:
            path: Path to the map file.

        Returns:
            MapData containing the number of drones and graph.

        Raises:
            ValueError: If the map contains invalid data.
            FileNotFoundError: If the file does not exist.
            OSError: If the file cannot be read.
        """
        graph = Graph()
        nb_drones: int | None = None

        try:
            with path.open("r", encoding="utf-8") as file:
                for line_number, raw_line in enumerate(file, start=1):

                    line = raw_line.split("#", 1)[0].strip()

                    if not line:
                        continue

                    try:
                        if nb_drones is None:
                            nb_drones = self._parse_nb_drones(line)
                            continue

                        self._parse_line(line, graph)

                    except ValueError as error:
                        raise ValueError(
                            f"Line {line_number}: {error}"
                        ) from error

        except FileNotFoundError:
            raise FileNotFoundError(
                f"Map file not found: {path}"
            ) from None

        if nb_drones is None:
            raise ValueError("Missing nb_drones declaration.")

        if graph.start_zone is None:
            raise ValueError("Missing start_hub.")

        if graph.end_zone is None:
            raise ValueError("Missing end_hub.")

        nb_connection = (
            sum(len(edges) for edges in graph.adjacency.values()) // 2
        )

        return MapData(
            nb_drones=nb_drones,
            graph=graph,
            nb_connection=nb_connection,
        )

    def _parse_nb_drones(self, line: str) -> int:
        """Parse the first meaningful line."""
        match = re.fullmatch(r"nb_drones:\s*(\d+)", line)

        if not match:
            raise ValueError(
                "The first declaration must be nb_drones: <number>."
            )

        nb_drones = int(match.group(1))

        if nb_drones <= 0 or nb_drones > 400:
            raise ValueError("Number of drones must be between 1 and 400")

        return nb_drones

    def _parse_line(self, line: str, graph: Graph) -> None:
        """Identify and parse a zone or connection declaration."""
        if ":" not in line:
            raise ValueError("Invalid declaration: missing ':'.")

        declaration, content = line.split(":", 1)

        declaration = declaration.strip()
        content = content.strip()

        if declaration in ("start_hub", "end_hub", "hub"):
            self._parse_zone(
                declaration,
                content,
                graph
            )

        elif declaration == "connection":
            self._parse_connection(content, graph)

        else:
            raise ValueError(
                f"Unknown declaration: {declaration}"
            )

    def _extract_metadata(
        self,
        content: str
    ) -> tuple[str, dict[str, str]]:
        """Extract the main content and optional metadata."""
        if "[" not in content and "]" not in content:
            return content.strip(), {}

        if (
            content.count("[") != 1
            or content.count("]") != 1
            or not content.endswith("]")
        ):
            raise ValueError("Invalid metadata brackets.")

        body, metadata_text = content.split("[", 1)

        metadata_text = metadata_text[:-1].strip()

        if not metadata_text:
            raise ValueError("Empty metadata block.")

        metadata: dict[str, str] = {}

        for item in metadata_text.split():
            if "=" not in item:
                raise ValueError(f"Invalid metadata: {item}")

            key, value = item.split("=", 1)

            if not key or not value:
                raise ValueError(f"Invalid metadata: {item}")

            if key in metadata:
                raise ValueError(f"Duplicate metadata key: {key}")

            metadata[key] = value

        return body.strip(), metadata

    def _parse_positive_int(
        self,
        value: str,
        field_name: str
    ) -> int:
        """Parse a strictly positive integer."""
        if not re.fullmatch(r"\d+", value):
            raise ValueError(
                f"{field_name} must be a positive integer."
            )

        number = int(value)

        if number <= 0:
            raise ValueError(
                f"{field_name} must be greater than zero."
            )

        return number

    def _parse_zone(
        self,
        declaration: str,
        content: str,
        graph: Graph
    ) -> None:
        """Parse and add a zone to the graph."""
        body, metadata = self._extract_metadata(content)

        match = re.fullmatch(
            r"(\S+)\s+(-?\d+)\s+(-?\d+)",
            body
        )

        if not match:
            raise ValueError("Invalid zone declaration.")

        name = match.group(1)
        x = int(match.group(2))
        y = int(match.group(3))

        if "-" in name:
            raise ValueError(
                "Zone names cannot contain dashes."
            )

        allowed_keys = {"zone", "color", "max_drones"}

        for key in metadata:
            if key not in allowed_keys:
                raise ValueError(
                    f"Unknown zone metadata: {key}"
                )

        zone_type_value = metadata.get("zone", "normal")

        try:
            zone_type = ZoneType(zone_type_value)
        except ValueError:
            raise ValueError(
                f"Invalid zone type: {zone_type_value}"
            ) from None

        if declaration == "start_hub" and not zone_type.is_accessible:
            raise ValueError("Start hub cannot be blocked.")

        for existing_zone in graph.zones.values():
            if existing_zone.x == x and existing_zone.y == y:
                raise ValueError(
                    f"Zone position ({x}, {y}) is already occupied "
                    f"by zone '{existing_zone.name}'."
                )
        raw_color = metadata.get("color")
        color = (
            ZoneColor.from_value(raw_color, default=zone_type.default_color)
            if raw_color is not None
            else None
        )

        if declaration in ("start_hub", "end_hub"):
            max_drones = 1
        else:
            max_drones = self._parse_positive_int(
                metadata.get("max_drones", "1"),
                "max_drones"
            )

        zone = Zone(
            name=name,
            x=x,
            y=y,
            zone_type=zone_type,
            color=color,
            max_drones=max_drones,
            is_start=(declaration == "start_hub"),
            is_end=(declaration == "end_hub")
        )

        graph.add_zone(zone)

    def _parse_connection(
        self,
        content: str,
        graph: Graph
    ) -> None:
        """Parse and add a bidirectional connection."""
        body, metadata = self._extract_metadata(content)

        match = re.fullmatch(
            r"(\S+)-(\S+)",
            body
        )

        if not match:
            raise ValueError(
                "Invalid connection. Expected: zone1-zone2."
            )

        zone_a_name = match.group(1)
        zone_b_name = match.group(2)

        allowed_keys = {"max_link_capacity"}

        for key in metadata:
            if key not in allowed_keys:
                raise ValueError(
                    f"Unknown connection metadata: {key}"
                )

        if zone_a_name not in graph.zones:
            raise ValueError(
                f"Unknown zone: {zone_a_name}"
            )

        if zone_b_name not in graph.zones:
            raise ValueError(
                f"Unknown zone: {zone_b_name}"
            )

        if zone_a_name == zone_b_name:
            raise ValueError(
                "A connection cannot link a zone to itself."
            )

        capacity = self._parse_positive_int(
            metadata.get("max_link_capacity", "1"),
            "max_link_capacity"
        )

        connection = Connection(
            zone_a=graph.get_zone(zone_a_name),
            zone_b=graph.get_zone(zone_b_name),
            max_link_capacity=capacity
        )

        graph.add_connection(connection)
