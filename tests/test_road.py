import unittest

from config import ACCELERATION, BRAKING, CAR_LENGTH, MAX_SPEED, MIN_GAP, TIME_STEP
from simulation.road import Road, Vehicle


class RoadTests(unittest.TestCase):
    def test_vehicle_creation_and_validation(self):
        vehicle = Vehicle(1, "North", is_ambulance=True)
        self.assertEqual(vehicle.kind, "ambulance")
        with self.assertRaises(ValueError):
            Vehicle(2, "North", position=1)

    def test_green_motion_obeys_acceleration_limit(self):
        road = Road("North")
        vehicle = Vehicle(1, "North", position=-20)
        road.add_vehicle(vehicle)
        road.update(TIME_STEP, green=True)
        self.assertEqual(vehicle.speed, ACCELERATION * TIME_STEP)
        self.assertAlmostEqual(vehicle.position, -20 + vehicle.speed * TIME_STEP / 2)

    def test_red_and_yellow_stop_when_vehicle_can_brake(self):
        for green in (False,):
            road = Road("North")
            vehicle = Vehicle(1, "North", position=-10, speed=4)
            road.add_vehicle(vehicle)
            road.update(TIME_STEP, green)
            self.assertLess(vehicle.position, 0)
            for _ in range(10):
                road.update(TIME_STEP, green)
            self.assertAlmostEqual(vehicle.position, 0.0, places=6)
            self.assertEqual(vehicle.speed, 0)

    def test_first_vehicle_stops_at_the_world_stop_line(self):
        road = Road("North")
        vehicle = Vehicle(1, "North", position=-30, speed=10)
        road.add_vehicle(vehicle)
        for _ in range(20):
            road.update(TIME_STEP, green=False)
        self.assertAlmostEqual(vehicle.position, 0.0, places=6)
        self.assertEqual(vehicle.speed, 0)

    def test_vehicle_too_close_to_stop_line_may_clear(self):
        road = Road("North")
        vehicle = Vehicle(1, "North", position=-1, speed=10)
        road.add_vehicle(vehicle)
        road.update(TIME_STEP, green=False)
        self.assertGreater(vehicle.position, 0)

    def test_vehicle_at_stop_line_does_not_stop_instantly_on_yellow(self):
        road = Road("North")
        vehicle = Vehicle(1, "North", position=0, speed=MAX_SPEED)
        road.add_vehicle(vehicle)
        road.update(TIME_STEP, green=False)
        self.assertGreater(vehicle.position, 0)
        self.assertGreaterEqual(vehicle.speed, MAX_SPEED - BRAKING * TIME_STEP)

    def test_followers_never_overlap(self):
        road = Road("North")
        road.add_vehicle(Vehicle(1, "North", position=-10, speed=5))
        road.add_vehicle(Vehicle(2, "North", position=-20, speed=5))
        for _ in range(100):
            road.update(TIME_STEP, green=True)
            vehicles = road.vehicles
            for leader, follower in zip(vehicles, vehicles[1:]):
                self.assertGreaterEqual(leader.position - follower.position, CAR_LENGTH + MIN_GAP - 1e-9)

    def test_crossing_removes_vehicle_once(self):
        road = Road("North")
        road.add_vehicle(Vehicle(1, "North", position=-1, speed=10))
        for _ in range(2):
            road.update(TIME_STEP, green=True)
        self.assertEqual(road.passed, 1)
        self.assertFalse(road.vehicles)

    def test_backlog_waits_and_releases_without_losing_identity(self):
        road = Road("North")
        first = Vehicle(1, "North")
        blocked = Vehicle(2, "North", is_ambulance=True)
        road.add_vehicle(first)
        road.add_vehicle(blocked)
        self.assertEqual(road.backlog, [blocked])
        road.update(TIME_STEP, green=False)
        self.assertEqual(blocked.wait_time, TIME_STEP)
        for _ in range(20):
            road.update(TIME_STEP, green=True)
            if blocked in road.vehicles:
                break
        self.assertIn(blocked, road.vehicles)
        self.assertTrue(blocked.is_ambulance)

    def test_queue_and_accounting_include_backlog(self):
        road = Road("North")
        vehicles = [Vehicle(index, "North") for index in range(1, 4)]
        for vehicle in vehicles:
            road.add_vehicle(vehicle)
        self.assertEqual(road.queue_count(), 3)
        self.assertEqual(len(road.all_vehicles()), 3)
        self.assertEqual(road.passed + len(road.all_vehicles()), 3)


if __name__ == "__main__":
    unittest.main()
