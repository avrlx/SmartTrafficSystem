import unittest

from config import MAX_WAIT_TIME, ROADS, TIME_STEP
from simulation.signal import Phase
from simulation.traffic import TrafficSimulation


def no_arrivals():
    return {road: 0.0 for road in ROADS}


class TrafficTests(unittest.TestCase):
    def test_same_seed_is_reproducible_and_different_seed_changes_traffic(self):
        rates = {road: 0.1 for road in ROADS}
        first = TrafficSimulation(seed=44, arrival_probabilities=rates)
        second = TrafficSimulation(seed=44, arrival_probabilities=rates)
        different = TrafficSimulation(seed=45, arrival_probabilities=rates)
        for _ in range(100):
            first.step()
            second.step()
            different.step()
        self.assertEqual(first.get_state(), second.get_state())
        self.assertNotEqual(first.get_state(), different.get_state())

    def test_live_ambulance_status_comes_from_the_simulation(self):
        simulation = TrafficSimulation(arrival_probabilities={road: 0.0 for road in ROADS}, ambulance_interval_s=None)
        ambulance = simulation.spawn("East", ambulance=True)
        ambulance.wait_time = 3.5
        state = simulation.get_state()
        self.assertEqual(state["ambulance_road"], "East")
        self.assertEqual(state["ambulance_axis"], "EW")
        self.assertEqual(state["ambulance_wait_time"], 3.5)
        self.assertEqual(state["countdown_seconds"], 10)

    def test_multiple_ambulance_directions_are_reported_and_served_safely(self):
        simulation = TrafficSimulation(arrival_probabilities={road: 0.0 for road in ROADS}, ambulance_interval_s=None)
        simulation.spawn("North", ambulance=True)
        simulation.spawn("East", ambulance=True)
        state = simulation.get_state()
        self.assertEqual(state["ambulance_axes"], ("NS", "EW"))
        self.assertEqual(state["ambulance_roads"], ("North", "East"))
        self.assertEqual(state["ambulance_axis"], "NS")

    def test_generation_uses_all_roads_and_accounting_never_loses_a_vehicle(self):
        simulation = TrafficSimulation(seed=7, arrival_probabilities={road: 1.0 for road in ROADS})
        simulation.step()
        self.assertEqual(simulation.created, len(ROADS))
        self.assertTrue(simulation.vehicle_accounting()["valid"])
        for _ in range(100):
            simulation.step()
            self.assertTrue(simulation.vehicle_accounting()["valid"])

    def test_full_entry_becomes_backlog_and_is_included_in_axis_queue(self):
        simulation = TrafficSimulation(seed=1, arrival_probabilities=no_arrivals())
        for _ in range(3):
            simulation.spawn("North")
        north = simulation.roads["North"]
        self.assertEqual(len(north.vehicles), 1)
        self.assertEqual(len(north.backlog), 2)
        self.assertEqual(north.queue_count(), 3)
        self.assertEqual(simulation.axis_queue("NS"), 3)
        self.assertTrue(simulation.vehicle_accounting()["valid"])

    def test_crossed_vehicle_remains_visible_in_simulation_transit(self):
        simulation = TrafficSimulation(seed=1, arrival_probabilities=no_arrivals())
        vehicle = simulation.spawn("North")
        vehicle.position, vehicle.speed = -1, 10
        simulation.step()
        simulation.step()
        self.assertEqual(simulation.total_vehicles_passed, 1)
        self.assertIn(vehicle, simulation.transit_vehicles)
        self.assertTrue(simulation.vehicle_accounting()["valid"])
        for _ in range(60):
            simulation.step()
        self.assertNotIn(vehicle, simulation.transit_vehicles)

    def test_axis_queue_uses_the_longer_road_and_backlog(self):
        simulation = TrafficSimulation(seed=1, arrival_probabilities=no_arrivals())
        for _ in range(2):
            simulation.spawn("North")
        for _ in range(4):
            simulation.spawn("South")
        for _ in range(3):
            simulation.spawn("East")
        simulation.spawn("West")
        state = simulation.get_state()
        self.assertEqual(state["ns_queue"], 4)
        self.assertEqual(state["ew_queue"], 3)

    def test_wait_cap_serves_waiting_axis_through_clearance(self):
        simulation = TrafficSimulation(seed=0, arrival_probabilities=no_arrivals())
        vehicle = simulation.spawn("East")
        vehicle.wait_time = MAX_WAIT_TIME
        for _ in range(20):
            simulation.step()
        self.assertEqual(simulation.signal.phase, Phase.YELLOW)
        for _ in range(6):
            simulation.step()
        self.assertEqual(simulation.signal.phase, Phase.ALL_RED)
        for _ in range(2):
            simulation.step()
        self.assertEqual(simulation.signal.phase, Phase.EW_GREEN)

    def test_simultaneous_wait_caps_choose_the_oldest_waiting_axis(self):
        simulation = TrafficSimulation(seed=0, arrival_probabilities=no_arrivals())
        simulation.spawn("North").wait_time = MAX_WAIT_TIME
        simulation.spawn("East").wait_time = MAX_WAIT_TIME
        simulation.step()
        self.assertEqual(simulation.max_wait_axis(), "EW")
        for _ in range(19):
            simulation.step()
        self.assertEqual(simulation.signal.phase, Phase.YELLOW)

    def test_headless_twenty_minute_episode_and_main_metrics(self):
        simulation = TrafficSimulation(seed=9, arrival_probabilities={road: 0.02 for road in ROADS})
        for _ in range(round(20 * 60 / TIME_STEP)):
            simulation.step()
        metrics = simulation.get_metrics()
        self.assertEqual(metrics["time"], 1200.0)
        self.assertTrue(simulation.vehicle_accounting()["valid"])
        self.assertEqual(metrics["total_vehicles_arrived"], simulation.created)


if __name__ == "__main__":
    unittest.main()
