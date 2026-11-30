from dataclasses import dataclass
from math import sqrt

from config import ACCELERATION, BRAKING, CAR_LENGTH, MAX_SPEED, MIN_GAP, ROAD_LENGTH


@dataclass
class Vehicle:
    """A vehicle's front-bumper position, measured from the stop line."""

    vehicle_id: int
    road: str
    position: float = -ROAD_LENGTH
    speed: float = 0.0
    is_ambulance: bool = False
    wait_time: float = 0.0
    arrival_time: float = 0.0

    def __post_init__(self):
        if self.position > 0:
            raise ValueError("Vehicle position must be upstream of the stop line at creation")
        if not 0 <= self.speed <= MAX_SPEED:
            raise ValueError("Vehicle speed must be between zero and MAX_SPEED")

    @property
    def kind(self):
        return "ambulance" if self.is_ambulance else "car"

    @property
    def waiting_time(self):
        return self.wait_time


class Road:
    """One incoming lane; vehicles are ordered front-most first."""

    _SPACING = CAR_LENGTH + MIN_GAP

    def __init__(self, name, road_length=ROAD_LENGTH):
        if road_length <= 0:
            raise ValueError("road_length must be positive")
        self.name = name
        self.road_length = float(road_length)
        self.vehicles = []
        self.backlog = []
        self.passed = 0
        self._next_vehicle_id = 1

    def add_vehicle(self, vehicle, arrival_time=0.0):
        """Add a Vehicle, or accept the legacy ``kind`` string form."""
        if not isinstance(vehicle, Vehicle):
            vehicle = Vehicle(
                self._next_vehicle_id,
                self.name,
                is_ambulance=vehicle == "ambulance",
                arrival_time=arrival_time,
            )
            self._next_vehicle_id += 1
        if vehicle.road != self.name:
            raise ValueError("Vehicle road does not match Road")
        if self._can_enter():
            self.vehicles.append(vehicle)
            self._sort()
        else:
            self.backlog.append(vehicle)
        return vehicle

    def _can_enter(self):
        # A new front bumper starts at -road_length, so its leader must be
        # at least one vehicle length plus the mandated gap ahead of it.
        return not self.vehicles or self.vehicles[-1].position >= -self.road_length + self._SPACING

    def _sort(self):
        self.vehicles.sort(key=lambda vehicle: vehicle.position, reverse=True)

    def queue_count(self):
        return sum(vehicle.speed < 0.5 for vehicle in self.vehicles) + len(self.backlog)

    def max_wait(self):
        return max((vehicle.wait_time for vehicle in self.all_vehicles()), default=0.0)

    def ambulance_present(self):
        return any(vehicle.is_ambulance for vehicle in self.all_vehicles())

    def update(self, dt, green, now=0.0):
        """Move front-to-back and return vehicles that cleared the junction.

        Yellow and all-red are passed as ``green=False``. A vehicle that was
        already too close to stop under maximum braking may clear the line;
        every other vehicle is held upstream of it.
        """
        if dt <= 0:
            raise ValueError("dt must be positive")
        self._sort()
        for vehicle in self.backlog:
            vehicle.wait_time += dt
        departed = []
        leader = None

        for vehicle in self.vehicles:
            old_position = vehicle.position
            old_speed = vehicle.speed
            target_speed = MAX_SPEED
            position_limit = None

            if leader is not None:
                position_limit = leader.position - self._SPACING
                gap = position_limit - old_position
                if gap <= MIN_GAP + leader.speed * dt:
                    target_speed = min(target_speed, leader.speed)

            can_clear_stop_line = green
            if not green and old_position < 0:
                distance = -old_position
                # Pick a speed for this time step that leaves exactly enough
                # distance to stop under the configured maximum braking rate.
                # This is solved in world coordinates, before renderer scaling.
                discriminant = (BRAKING * dt) ** 2 - 4 * (BRAKING * dt * old_speed - 2 * BRAKING * distance)
                can_clear_stop_line = discriminant < 0
                if not can_clear_stop_line:
                    stopping_speed = max(0.0, (-BRAKING * dt + sqrt(discriminant)) / 2)
                    # Do not accelerate towards a red light.  The old code
                    # braked at once, which stranded queues far before zebra.
                    target_speed = min(target_speed, old_speed, stopping_speed)
                    position_limit = min(position_limit, 0.0) if position_limit is not None else 0.0
            elif not green:
                # The front bumper already reached the line under green; it is
                # committed to clearing rather than stopping instantaneously.
                can_clear_stop_line = True

            if target_speed >= old_speed:
                new_speed = min(target_speed, old_speed + ACCELERATION * dt)
            else:
                new_speed = max(target_speed, old_speed - BRAKING * dt)
            new_position = old_position + (old_speed + new_speed) * dt / 2

            if position_limit is not None and new_position > position_limit:
                new_position = position_limit
                new_speed = max(0.0, min(new_speed, 2 * (new_position - old_position) / dt - old_speed))
            if not can_clear_stop_line and new_position >= 0:
                new_position = -1e-9
                new_speed = 0.0

            vehicle.position = new_position
            vehicle.speed = new_speed
            if vehicle.speed < 0.5:
                vehicle.wait_time += dt
            if vehicle.position >= CAR_LENGTH:
                departed.append(vehicle)
            leader = vehicle

        if departed:
            departed_ids = {id(vehicle) for vehicle in departed}
            self.vehicles = [vehicle for vehicle in self.vehicles if id(vehicle) not in departed_ids]
            self.passed += len(departed)
        self._release_backlog()
        return departed

    def step(self, dt, green):
        """Backward-compatible spelling for ``update``."""
        return self.update(dt, green)

    def _release_backlog(self):
        while self.backlog and self._can_enter():
            vehicle = self.backlog.pop(0)
            vehicle.position = -self.road_length
            self.vehicles.append(vehicle)
            self._sort()

    def all_vehicles(self):
        return [*self.vehicles, *self.backlog]
