
from fly_in.models.drone import Drone, DroneStatus
from fly_in.models.zone import Zone


class TestDrone:

    def test_drone_creation(self, drone: Drone) -> None:
        assert drone.id == 1
        assert drone.current_zone.name == "start"
        assert drone.destination.name == "end"
        assert drone.status == DroneStatus.WAITING

    def test_drone_wait(self, drone: Drone) -> None:
        drone.wait()

        assert drone.status == DroneStatus.WAITING
        assert drone.turns_elapsed == 1

    def test_drone_move(
        self,
        drone: Drone,
        normal_zone: Zone,
    ) -> None:
        drone.move_to(normal_zone)

        assert drone.current_zone is normal_zone
        assert drone.status == DroneStatus.MOVING
        assert drone.turns_elapsed == 1

    def test_drone_delivery(self, drone: Drone) -> None:
        drone.deliver()

        assert drone.status == DroneStatus.DELIVERED
        assert drone.is_delivered is True

    def test_drone_not_delivered(self, drone: Drone) -> None:
        assert drone.is_delivered is False

    def test_next_zone(self, drone: Drone) -> None:
        drone.path = [
            drone.destination,
        ]

        assert drone.next_zone is drone.destination

    def test_next_zone_when_path_finished(
        self,
        drone: Drone,
    ) -> None:
        drone.path = [drone.destination]
        drone.path_index = 1

        assert drone.next_zone is None
