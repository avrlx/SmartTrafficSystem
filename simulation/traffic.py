import random

from config import (
    AMBULANCE_PROBABILITY,
    AXIS_ROADS,
    MAX_WAIT_TIME,
    ROADS,
    TIME_STEP,
    VEHICLE_ARRIVAL_RATE_PER_MIN,
)
from simulation.road import Road, Vehicle
from simulation.signal import Phase, TrafficSignal


class TrafficSimulation:
    """Seeded, headless four-road traffic simulation."""

    def __init__(self, seed=0, arrival_probabilities=None, signal=None):
        self.rng = random.Random(seed)
        self.seed = seed
        self.roads = {name: Road(name) for name in ROADS}
        self.signal = signal if signal is not None else TrafficSignal()
        default_probability = VEHICLE_ARRIVAL_RATE_PER_MIN * TIME_STEP / 60.0
        self.arrival_probabilities = {road: default_probability for road in ROADS}
        if arrival_probabilities:
            unknown_roads = set(arrival_probabilities) - set(ROADS)
            if unknown_roads:
                raise ValueError(f"unknown roads: {sorted(unknown_roads)}")
            self.arrival_probabilities.update(arrival_probabilities)
        if any(not 0 <= probability <= 1 for probability in self.arrival_probabilities.values()):
            raise ValueError("arrival probabilities must be between zero and one")

        self.time = 0.0
        self.next_vehicle_id = 1
        self.created = 0
        self.total_vehicles_arrived = 0
        self.total_vehicles_passed = 0
        self.total_ambulances_arrived = 0
        self.total_ambulances_passed = 0
        self._passed_wait_total = 0.0
        self._passed_wait_count = 0
        self._passed_wait_max = 0.0
        self._ambulance_delay_total = 0.0
        self._ambulance_delay_count = 0

    def spawn(self, road_name, ambulance=False):
        if road_name not in self.roads:
            raise ValueError(f"unknown road: {road_name}")
        vehicle = Vehicle(
            self.next_vehicle_id,
            road_name,
            is_ambulance=bool(ambulance),
            arrival_time=self.time,
        )
        self.next_vehicle_id += 1
        self.created += 1
        self.total_vehicles_arrived += 1
        if vehicle.is_ambulance:
            self.total_ambulances_arrived += 1
        self.roads[road_name].add_vehicle(vehicle)
        return vehicle

    def _spawn_random(self):
        for road in ROADS:
            if self.rng.random() < self.arrival_probabilities[road]:
                self.spawn(road, ambulance=self.rng.random() < AMBULANCE_PROBABILITY)

    def axis_queue(self, axis):
        if axis not in AXIS_ROADS:
            raise ValueError("axis must be NS or EW")
        return max(self.roads[road].queue_count() for road in AXIS_ROADS[axis])

    def max_wait_axis(self):
        waits = {
            axis: max(self.roads[road].max_wait() for road in roads)
            for axis, roads in AXIS_ROADS.items()
        }
        eligible = [axis for axis in ("NS", "EW") if waits[axis] >= MAX_WAIT_TIME]
        return max(eligible, key=lambda axis: waits[axis]) if eligible else None

    def detected_ambulance_axis(self):
        axes = [
            axis
            for axis, roads in AXIS_ROADS.items()
            if any(vehicle.is_ambulance for road in roads for vehicle in self.roads[road].all_vehicles())
        ]
        if not axes:
            return None
        return self.signal.green_axis if self.signal.green_axis in axes else axes[0]

    def step(self, requested_axis=None):
        self._spawn_random()
        green_axis = self.signal.vehicle_green_axis()
        for road_name, road in self.roads.items():
            departed = road.update(TIME_STEP, green=road_name in AXIS_ROADS.get(green_axis, ()))
            self.total_vehicles_passed += len(departed)
            self.total_ambulances_passed += sum(vehicle.is_ambulance for vehicle in departed)
            for vehicle in departed:
                self._passed_wait_total += vehicle.wait_time
                self._passed_wait_count += 1
                self._passed_wait_max = max(self._passed_wait_max, vehicle.wait_time)
                if vehicle.is_ambulance:
                    self._ambulance_delay_total += vehicle.wait_time
                    self._ambulance_delay_count += 1
        self.time += TIME_STEP
        self.signal.update(
            TIME_STEP,
            requested_axis=requested_axis,
            ambulance_axis=self.detected_ambulance_axis(),
            max_wait_axis=self.max_wait_axis(),
        )

    def get_state(self):
        green_axis = self.signal.vehicle_green_axis()
        return {
            "time": self.time,
            "phase": self.signal.phase.value,
            "green_axis": green_axis,
            "current_green": green_axis or self.signal.green_axis,
            "queues": {road: self.roads[road].queue_count() for road in ROADS},
            "axis_queues": {axis: self.axis_queue(axis) for axis in AXIS_ROADS},
            "ns_queue": self.axis_queue("NS"),
            "ew_queue": self.axis_queue("EW"),
            "waiting_times": {
                road: [vehicle.wait_time for vehicle in self.roads[road].all_vehicles()]
                for road in ROADS
            },
            "ambulance_axis": self.detected_ambulance_axis(),
        }

    def vehicle_accounting(self):
        remaining = sum(len(road.vehicles) + len(road.backlog) for road in self.roads.values())
        return {
            "created": self.created,
            "passed": self.total_vehicles_passed,
            "remaining": remaining,
            "valid": self.created == self.total_vehicles_passed + remaining,
        }

    def get_metrics(self):
        """Stable summary used by the command-line entry point and dashboards."""
        active_waits = [vehicle.wait_time for road in self.roads.values() for vehicle in road.all_vehicles()]
        wait_total = self._passed_wait_total + sum(active_waits)
        wait_count = self._passed_wait_count + len(active_waits)
        return {
            "time": self.time,
            "signal_phase": self.signal.phase.value,
            "vehicle_queues": {road: self.roads[road].queue_count() for road in ROADS},
            "total_vehicles_arrived": self.total_vehicles_arrived,
            "total_vehicles_passed": self.total_vehicles_passed,
            "ambulances_arrived": self.total_ambulances_arrived,
            "ambulances_passed": self.total_ambulances_passed,
            "average_vehicle_wait": wait_total / wait_count if wait_count else 0.0,
            "max_vehicle_wait": max(self._passed_wait_max, max(active_waits, default=0.0)),
            "average_ambulance_delay": (
                self._ambulance_delay_total / self._ambulance_delay_count
                if self._ambulance_delay_count else 0.0
            ),
            "pedestrians_waiting": 0,
            "pedestrians_served": 0,
            "pedestrian_average_wait": 0.0,
        }
