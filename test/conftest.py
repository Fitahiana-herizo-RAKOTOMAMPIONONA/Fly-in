
import pytest

from fly_in.models.zone import Zone, ZoneType
from fly_in.models.connection import Connection
from fly_in.models.drone import Drone
from fly_in.models.graph import Graph


@pytest.fixture
def start_zone() -> Zone:
    return Zone(
        name="start",
        x=0,
        y=0,
        is_start=True,
    )


@pytest.fixture
def end_zone() -> Zone:
    return Zone(
        name="end",
        x=10,
        y=10,
        is_end=True,
    )


@pytest.fixture
def normal_zone() -> Zone:
    return Zone(
        name="hub_a",
        x=5,
        y=5,
        zone_type=ZoneType.NORMAL,
        max_drones=2,
    )


@pytest.fixture
def restricted_zone() -> Zone:
    return Zone(
        name="restricted_a",
        x=7,
        y=7,
        zone_type=ZoneType.RESTRICTED,
    )


@pytest.fixture
def connection(
    start_zone: Zone,
    normal_zone: Zone,
) -> Connection:
    return Connection(
        zone_a=start_zone,
        zone_b=normal_zone,
        max_link_capacity=2,
    )


@pytest.fixture
def drone(
    start_zone: Zone,
    end_zone: Zone,
) -> Drone:
    return Drone(
        id=1,
        current_zone=start_zone,
        destination=end_zone,
    )


@pytest.fixture
def graph(
    start_zone: Zone,
    normal_zone: Zone,
    end_zone: Zone,
) -> Graph:
    graph = Graph()

    graph.add_zone(start_zone)
    graph.add_zone(normal_zone)
    graph.add_zone(end_zone)

    return graph
