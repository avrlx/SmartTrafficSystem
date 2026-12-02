import random

from config import (
    ACCELERATION,
    AMBULANCE_ARRIVAL_INTERVAL_S,
    AMBULANCE_ARRIVAL_START_S,
    AMBULANCE_PROBABILITY,
    AXIS_ROADS,
    MAX_SPEED,
    MAX_WAIT_TIME,
    ROAD_LENGTH,
    ROADS,
    TIME_STEP,
    VEHICLE_ARRIVAL_RATE_PER_MIN,
)
from simulation.road import Road, Vehicle
from simulation.signal import Phase, TrafficSignal


class TrafficSimulation:
    """Seeded, headless four-road traffic simulation."""

    def __init__(self, seed=0, arrival_probabilities=None, signal=None, arrival_schedule=None,
                 ambulance_interval_s=AMBULANCE_ARRIVAL_INTERVAL_S, ambulance_priority=True):
        self.rng = random.Random(seed)
        self.seed = seed
        self.roads = {name: Road(name) for name in ROADS}
        self.signal = signal if signal is not None else TrafficSignal()
        self.ambulance_priority = ambulance_priority
        default_probability = VEHICLE_ARRIVAL_RATE_PER_MIN * TIME_STEP / 60.0
        self.arrival_probabilities = {road: default_probability for road in ROADS}
        if arrival_probabilities:
            unknown_roads = set(arrival_probabilities) - set(ROADS)
            if unknown_roads:
                raise ValueError(f"unknown roads: {sorted(unknown_roads)}")
            self.arrival_probabilities.update(arrival_probabilities)
        if any(not 0 <= probability <= 1 for probability in self.arrival_probabilities.values()):
            raise ValueError("arrival probabilities must be between zero and one")

        # A precomputed schedule makes controller comparisons fair: it replaces
        # random generation rather than consuming a second random stream.
        aliases = {"N": "North", "S": "South", "E": "East", "W": "West"}
        self._uses_schedule = arrival_schedule is not None
        self._arrival_schedule = []
        if arrival_schedule is not None:
            for item in arrival_schedule:
                try:
                    time_s, road = float(item.time_s), item.road
                    ambulance = bool(item.is_ambulance)
                except AttributeError:
                    time_s, road, *rest = item
                    ambulance = bool(rest[0]) if rest else False
                road = aliases.get(road, road)
                if road not in self.roads or time_s < 0:
                    raise ValueError("schedule contains an invalid arrival")
                self._arrival_schedule.append((time_s, road, ambulance))
            self._arrival_schedule.sort(key=lambda event: event[0])
        self._schedule_index = 0
        if ambulance_interval_s is not None and ambulance_interval_s <= 0:
            raise ValueError("ambulance_interval_s must be positive or None")
        self._ambulance_interval_s = None if self._uses_schedule else ambulance_interval_s
        self._next_ambulance_time = AMBULANCE_ARRIVAL_START_S if self._ambulance_interval_s else None
        self._ambulance_rng = random.Random(f"ambulance:{seed}")
        self.last_arrivals = []
        self.last_departed = []
        # Vehicles are counted as passed at the stop line, but remain observable
        # until they leave the rendered outbound road.  They never affect queues,
        # controllers, or evaluation metrics.
        self._transit_vehicles = []
        self.last_safety_override = None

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
        while self._next_ambulance_time is not None and self.time + 1e-9 >= self._next_ambulance_time:
            self.last_arrivals.append(self.spawn(self._ambulance_rng.choice(ROADS), ambulance=True))
            self._next_ambulance_time += self._ambulance_interval_s

    def _spawn_scheduled(self):
        while (self._schedule_index < len(self._arrival_schedule)
               and self._arrival_schedule[self._schedule_index][0] <= self.time + 1e-9):
            _, road, ambulance = self._arrival_schedule[self._schedule_index]
            self.last_arrivals.append(self.spawn(road, ambulance=ambulance))
            self._schedule_index += 1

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
        axes = self.detected_ambulance_axes()
        if not axes:
            return None
        return self.signal.green_axis if self.signal.green_axis in axes else axes[0]

    def detected_ambulance_axes(self):
        """All incoming axes with emergency vehicles, in deterministic order."""
        return tuple(
            axis
            for axis, roads in AXIS_ROADS.items()
            if any(vehicle.is_ambulance for road in roads for vehicle in self.roads[road].all_vehicles())
        )

    def active_ambulance(self):
        """Return the nearest incoming ambulance, if any, for live status."""
        ambulances = [vehicle for road in self.roads.values() for vehicle in road.all_vehicles()
                      if vehicle.is_ambulance]
        return max(ambulances, key=lambda vehicle: vehicle.position, default=None)

    @property
    def transit_vehicles(self):
        """Read-only vehicles that have crossed and are leaving the junction."""
        return tuple(self._transit_vehicles)

    def _advance_transit(self):
        exit_distance = ROAD_LENGTH * 1.4
        remaining = []
        for vehicle in self._transit_vehicles:
            vehicle.speed = min(MAX_SPEED, vehicle.speed + ACCELERATION * TIME_STEP)
            vehicle.position += vehicle.speed * TIME_STEP
            if vehicle.position < exit_distance:
                remaining.append(vehicle)
        self._transit_vehicles = remaining

    def step(self, requested_axis=None):
        self.last_arrivals = []
        self.last_departed = []
        self.last_safety_override = None
        self._advance_transit()
        if self._uses_schedule:
            self._spawn_scheduled()
        else:
            self._spawn_random()
        green_axis = self.signal.vehicle_green_axis()
        for road_name, road in self.roads.items():
            departed = road.update(TIME_STEP, green=road_name in AXIS_ROADS.get(green_axis, ()))
            self.last_departed.extend(departed)
            self._transit_vehicles.extend(departed)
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
        ambulance_axis = self.detected_ambulance_axis() if self.ambulance_priority else None
        max_wait_axis = self.max_wait_axis()
        priority_axis = ambulance_axis or max_wait_axis
        if priority_axis and priority_axis != requested_axis:
            self.last_safety_override = {
                "axis": priority_axis,
                "reason": "ambulance priority" if ambulance_axis else "90-second wait cap",
            }
        self.signal.update(
            TIME_STEP,
            requested_axis=requested_axis,
            ambulance_axis=ambulance_axis,
            max_wait_axis=max_wait_axis,
        )

    def get_state(self):
        green_axis = self.signal.vehicle_green_axis()
        ambulance = self.active_ambulance()
        ambulance_axis = self.detected_ambulance_axis()
        ambulance_axes = self.detected_ambulance_axes()
        ambulance_roads = tuple(
            road for road in ROADS if any(vehicle.is_ambulance for vehicle in self.roads[road].all_vehicles())
        )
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
            "phase_remaining": self.signal.remaining_time,
            "countdown_seconds": self.signal.countdown_seconds,
            "ambulance_axis": ambulance_axis,
            "ambulance_axes": ambulance_axes,
            "ambulance_road": ambulance.road if ambulance else None,
            "ambulance_roads": ambulance_roads,
            "ambulance_wait_time": ambulance.wait_time if ambulance else 0.0,
            "ambulance_priority_status": (
                "disabled" if not self.ambulance_priority else
                "active green" if ambulance_axis == green_axis else "safe clearance requested"
                if ambulance_axis else "inactive"
            ),
            "ambulance_passed": self.total_ambulances_passed,
            "vehicles_in_transit": len(self._transit_vehicles),
            "safety_override": self.last_safety_override,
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
