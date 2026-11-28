
import random

from config import (
    TIME_STEP,
    ROADS,
    VEHICLE_ARRIVAL_RATE_PER_MIN,
    AMBULANCE_PROBABILITY,
)

from simulation.road import Road
from simulation.pedestrian import PedestrianSystem
from simulation.signal import SignalController


class TrafficSimulation:
    def __init__(self, seed=42):
        random.seed(seed)

        self.roads = {
            name: Road(name) for name in ROADS
        }

        self.pedestrians = PedestrianSystem()
        self.signal = SignalController()

        self.time = 0.0

        self.total_vehicles_arrived = 0
        self.total_vehicles_passed = 0
        self.total_ambulances_arrived = 0
        self.total_ambulances_passed = 0

    def generate_vehicles(self):
        probability = (
            VEHICLE_ARRIVAL_RATE_PER_MIN
            * TIME_STEP / 60
        )

        for road in self.roads.values():
            if random.random() < probability:
                is_ambulance = (
                    random.random() < AMBULANCE_PROBABILITY
                )

                kind = "ambulance" if is_ambulance else "car"

                road.add_vehicle(
                    kind=kind,
                    arrival_time=self.time
                )

                self.total_vehicles_arrived += 1

                if is_ambulance:
                    self.total_ambulances_arrived += 1

    def step(self):
        self.time += TIME_STEP

        # Generate new vehicle and pedestrian arrivals.
        self.generate_vehicles()
        self.pedestrians.step(self.time, TIME_STEP)

        # Determine which roads currently have green.
        green_axis = self.signal.vehicle_green_axis()

        if green_axis == "NS":
            green_roads = ["North", "South"]
        elif green_axis == "EW":
            green_roads = ["East", "West"]
        else:
            green_roads = []

        # Update all four roads.
        for name, road in self.roads.items():
            departed = road.step(
                TIME_STEP,
                green=name in green_roads
            )

            self.total_vehicles_passed += len(departed)

            self.total_ambulances_passed += sum(
                1 for vehicle in departed
                if vehicle.is_ambulance
            )

        # Update signal state after this time step.
        ambulance_axis = self.get_ambulance_axis()

        self.signal.step(
            TIME_STEP,
            self.time,
            self.pedestrians,
            ambulance_axis=ambulance_axis
)

    def get_metrics(self):
        return {
            "time": round(self.time, 1),
            "signal_phase": self.signal.phase,
            "vehicle_queues": {
                name: road.queue_count()
                for name, road in self.roads.items()
            },
            "total_vehicles_arrived": self.total_vehicles_arrived,
            "total_vehicles_passed": self.total_vehicles_passed,
            "ambulances_arrived": self.total_ambulances_arrived,
            "ambulances_passed": self.total_ambulances_passed,
            "pedestrians_waiting": self.pedestrians.waiting_count(),
            "pedestrians_served": self.pedestrians.total_served,
            "pedestrian_average_wait": round(
                self.pedestrians.average_wait(), 2
            ),
        }
    
    def get_ambulance_axis(self):
        """Return the axis of the oldest waiting ambulance."""

        ambulances = []

        for road_name, road in self.roads.items():
            for vehicle in road.vehicles + road.backlog:
                if vehicle.is_ambulance:
                    axis = (
                        "NS"
                        if road_name in ("North", "South")
                        else "EW"
                    )

                    ambulances.append(
                        (vehicle.arrival_time, axis)
                    )

        if not ambulances:
            return None

        return min(ambulances, key=lambda item: item[0])[1]

