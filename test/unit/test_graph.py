
import pytest

from fly_in.models.graph import Graph
from fly_in.models.zone import Zone
from fly_in.models.connection import Connection


class TestGraph:

    def test_add_zone(
        self,
        graph: Graph,
    ) -> None:
        assert "start" in graph.zones
        assert "hub_a" in graph.zones
        assert "end" in graph.zones

    def test_start_and_end_zone(
        self,
        graph: Graph,
        start_zone: Zone,
        end_zone: Zone,
    ) -> None:
        assert graph.start_zone is start_zone
        assert graph.end_zone is end_zone

    def test_get_zone(self, graph: Graph) -> None:
        zone = graph.get_zone("hub_a")

        assert zone.name == "hub_a"

    def test_get_unknown_zone(self, graph: Graph) -> None:
        with pytest.raises(KeyError):
            graph.get_zone("unknown")

    def test_add_connection(
        self,
        graph: Graph,
        start_zone: Zone,
        normal_zone: Zone,
    ) -> None:
        connection = Connection(
            zone_a=start_zone,
            zone_b=normal_zone,
        )

        graph.add_connection(connection)

        assert connection in graph.adjacency["start"]
        assert connection in graph.adjacency["hub_a"]

    def test_connection_is_bidirectional(
        self,
        graph: Graph,
        start_zone: Zone,
        normal_zone: Zone,
    ) -> None:
        connection = Connection(
            zone_a=start_zone,
            zone_b=normal_zone,
        )

        graph.add_connection(connection)

        from_start = graph.get_connections("start")
        from_hub = graph.get_connections("hub_a")

        assert connection in from_start
        assert connection in from_hub

    def test_duplicate_zone_raises_error(
        self,
        graph: Graph,
        normal_zone: Zone,
    ) -> None:
        with pytest.raises(ValueError):
            graph.add_zone(normal_zone)

    def test_duplicate_connection_raises_error(
        self,
        graph: Graph,
        start_zone: Zone,
        normal_zone: Zone,
    ) -> None:
        graph.add_connection(
            Connection(start_zone, normal_zone)
        )

        with pytest.raises(ValueError):
            graph.add_connection(
                Connection(normal_zone, start_zone)
            )

    def test_unknown_connection_zone_raises_error(
        self,
        graph: Graph,
        start_zone: Zone,
    ) -> None:
        unknown = Zone(name="unknown", x=20, y=20)

        with pytest.raises(ValueError):
            graph.add_connection(
                Connection(start_zone, unknown)
            )

    def test_get_connections_unknown_zone(
        self,
        graph: Graph,
    ) -> None:
        with pytest.raises(KeyError):
            graph.get_connections("unknown")
