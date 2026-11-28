
import random

from dataclasses import dataclass

from config import (
    ROAD_LENGTH,
    CAR_LENGTH,
    MIN_GAP,
    MAX_SPEED,
    ACCELERATION,
    BRAKING,
)


@dataclass
class Vehicle:
    vehicle_id: int
    kind: str = "car"
    position: float = ROAD_LENGTH
    speed: float = 0.0
    arrival_time: float = 0.0
    waiting_time: float = 0.0

    @property
    def is_ambulance(self):
        return self.kind == "ambulance"


class Road:
    def __init__(self, name):
        self.name = name
        self.vehicles = []
        self.backlog = []
        self.next_vehicle_id = 1

    def add_vehicle(self, kind="car", arrival_time=0.0):
        vehicle = Vehicle(
            vehicle_id=self.next_vehicle_id,
            kind=kind,
            arrival_time=arrival_time
        )

        self.next_vehicle_id += 1
        self.backlog.append(vehicle)
        self.release_backlog()

        return vehicle

    def release_backlog(self):
        while self.backlog:
            if self.vehicles:
                rear_position = max(
                    vehicle.position for vehicle in self.vehicles
                )

                required_space = CAR_LENGTH + MIN_GAP

                if rear_position > ROAD_LENGTH - required_space:
                    break

            vehicle = self.backlog.pop(0)
            self.vehicles.append(vehicle)

        self.vehicles.sort(key=lambda v: v.position)

    def step(self, dt, green):
        """Move vehicles toward the junction and return departures."""

        self.vehicles.sort(key=lambda v: v.position)

        remaining = []
        departed = []
        previous_position = None

        for vehicle in self.vehicles:
            minimum_position = (
                0.0 if previous_position is None
                else previous_position + CAR_LENGTH + MIN_GAP
            )

            distance_to_boundary = max(
                0.0,
                vehicle.position - minimum_position
            )

            stopping_distance = (
                vehicle.speed ** 2 / (2 * BRAKING)
                if BRAKING > 0 else 0.0
            )

            if green or distance_to_boundary > stopping_distance + 2.0:
                new_speed = min(
                    MAX_SPEED,
                    vehicle.speed + ACCELERATION * dt
                )
            else:
                new_speed = max(
                    0.0,
                    vehicle.speed - BRAKING * dt
                )

            distance = (vehicle.speed + new_speed) * 0.5 * dt
            new_position = vehicle.position - distance

            # A vehicle at the stop line may pass only on green.
            if previous_position is None and green and new_position <= 0:
                departed.append(vehicle)
                previous_position = 0.0
                continue

            # Maintain a safe gap behind the vehicle ahead.
            if new_position < minimum_position:
                new_position = minimum_position
                new_speed = 0.0

            vehicle.position = new_position
            vehicle.speed = new_speed

            if vehicle.speed < 0.5:
                vehicle.waiting_time += dt

            remaining.append(vehicle)
            previous_position = vehicle.position

        self.vehicles = remaining
        self.release_backlog()

        return departed

    def queue_count(self):
        stopped = sum(
            1 for vehicle in self.vehicles
            if vehicle.speed < 0.5
        )

        return stopped + len(self.backlog)

    def ambulance_present(self):
        return any(
            vehicle.is_ambulance for vehicle in self.vehicles
        ) or any(
            vehicle.is_ambulance for vehicle in self.backlog
        )
