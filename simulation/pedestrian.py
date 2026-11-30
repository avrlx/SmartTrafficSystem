
import random

from config import (
    PEDESTRIAN_CROSSINGS,
    PEDESTRIAN_ARRIVAL_RATE_PER_MIN,
    PEDESTRIAN_WALK_DURATION,
)


class PedestrianSystem:
    def __init__(self, seed=None, rng=None):
        if rng is not None and seed is not None:
            raise ValueError("pass either seed or rng, not both")
        self.rng = rng if rng is not None else random.Random(seed)
        self.queues = {
            name: [] for name in PEDESTRIAN_CROSSINGS
        }

        self.walking = False
        self.walk_end_time = 0.0

        self.total_arrived = 0
        self.total_served = 0
        self.total_wait_time = 0.0

    def step(self, current_time, dt):
        """Generate arrivals and update the pedestrian phase."""

        if self.walking and current_time >= self.walk_end_time:
            self.walking = False

        arrival_probability = (
            PEDESTRIAN_ARRIVAL_RATE_PER_MIN * dt / 60
        )

        for crossing in PEDESTRIAN_CROSSINGS:
            if self.rng.random() < arrival_probability:
                self.queues[crossing].append(current_time)
                self.total_arrived += 1

    def waiting_count(self):
        return sum(len(queue) for queue in self.queues.values())

    def has_demand(self):
        return self.waiting_count() > 0

    def oldest_wait(self, current_time):
        arrival_times = [
            arrival
            for queue in self.queues.values()
            for arrival in queue
        ]

        if not arrival_times:
            return 0.0

        return current_time - min(arrival_times)

    def start_walk(self, current_time):
        """Start a shared pedestrian phase and serve current queues."""

        if self.walking or not self.has_demand():
            return False

        for crossing in PEDESTRIAN_CROSSINGS:
            queue = self.queues[crossing]

            for arrival_time in queue:
                self.total_wait_time += current_time - arrival_time

            self.total_served += len(queue)
            self.queues[crossing] = []

        self.walking = True
        self.walk_end_time = (
            current_time + PEDESTRIAN_WALK_DURATION
        )

        return True

    def average_wait(self):
        if self.total_served == 0:
            return 0.0

        return self.total_wait_time / self.total_served
