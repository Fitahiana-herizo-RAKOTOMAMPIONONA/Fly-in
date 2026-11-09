
from fly_in.models.zone import Zone, ZoneType


class TestZone:

    def test_zone_creation(self, normal_zone: Zone) -> None:
        assert normal_zone.name == "hub_a"
        assert normal_zone.x == 5
        assert normal_zone.y == 5
        assert normal_zone.zone_type == ZoneType.NORMAL

    def test_default_capacity(self) -> None:
        zone = Zone(name="hub", x=0, y=0)

        assert zone.max_drones == 1
        assert zone.remaining_capacity == 1

    def test_remaining_capacity(self, normal_zone: Zone) -> None:
        normal_zone.drones.append(None)  # type: ignore[arg-type]

        assert normal_zone.remaining_capacity == 1

    def test_start_zone_has_infinite_capacity(
        self,
        start_zone: Zone,
    ) -> None:
        assert start_zone.capacity == float("inf")

    def test_end_zone_has_infinite_capacity(
        self,
        end_zone: Zone,
    ) -> None:
        assert end_zone.capacity == float("inf")

    def test_blocked_zone_creation(self) -> None:
        zone = Zone(
            name="obstacle",
            x=3,
            y=3,
            zone_type=ZoneType.BLOCKED,
        )

        assert zone.zone_type == ZoneType.BLOCKED

    def test_priority_is_distinct_from_normal(self) -> None:
        assert ZoneType.PRIORITY is not ZoneType.NORMAL
