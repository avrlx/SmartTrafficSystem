"""Centralized metrics for traffic simulation episodes.

The simulation/evaluation code should feed measurements into MetricsCollector.
Waiting-time totals should include vehicles that have not passed by episode end.
"""
from __future__ import annotations

from dataclasses import dataclass
from math import ceil
from typing import Iterable, Optional


@dataclass(frozen=True)
class EpisodeMetrics:
    vehicles_arrived: int
    vehicles_passed: int
    vehicles_remaining: int
    average_wait_s: float
    worst_wait_s: float
    percentile_95_wait_s: float
    vehicles_passed_per_hour: float
    average_queue: float
    switches_per_hour: float
    ambulance_delays_s: tuple[float, ...]
    average_ambulance_delay_s: float


def percentile(values: Iterable[float], percentile_value: float) -> float:
    """Nearest-rank percentile; percentile_value must be in [0, 100]."""
    values = sorted(float(v) for v in values)
    if not values:
        return 0.0
    if not 0 <= percentile_value <= 100:
        raise ValueError("percentile_value must be between 0 and 100")
    rank = max(1, ceil(percentile_value / 100.0 * len(values)))
    return values[rank - 1]


class MetricsCollector:
    """Collect per-episode counts and vehicle wait measurements.

    Register each vehicle exactly once when it arrives, and update its final or
    current accumulated wait with set_vehicle_wait(). Queue samples are taken
    once per simulation step via record_queue(). Passed vehicles are counted
    separately; unfinished vehicles still contribute to average/worst waits.
    """

    def __init__(self, episode_duration_s: float):
        if episode_duration_s <= 0:
            raise ValueError("episode_duration_s must be positive")
        self.duration_s = float(episode_duration_s)
        self._wait_by_id: dict[object, float] = {}
        self._passed_ids: set[object] = set()
        self._ambulance_ids: set[object] = set()
        self._ambulance_delay_by_id: dict[object, float] = {}
        self._queue_samples: list[float] = []
        self._switch_count = 0

    def register_vehicle(self, vehicle_id: object, *, ambulance: bool = False) -> None:
        if vehicle_id in self._wait_by_id:
            raise ValueError(f"vehicle {vehicle_id!r} already registered")
        self._wait_by_id[vehicle_id] = 0.0
        if ambulance:
            self._ambulance_ids.add(vehicle_id)

    def set_vehicle_wait(self, vehicle_id: object, wait_s: float) -> None:
        if vehicle_id not in self._wait_by_id:
            raise KeyError(f"vehicle {vehicle_id!r} has not been registered")
        if wait_s < 0:
            raise ValueError("wait_s cannot be negative")
        self._wait_by_id[vehicle_id] = float(wait_s)

    def mark_passed(self, vehicle_id: object) -> None:
        if vehicle_id not in self._wait_by_id:
            raise KeyError(f"vehicle {vehicle_id!r} has not been registered")
        self._passed_ids.add(vehicle_id)

    def record_queue(self, total_queue: float) -> None:
        if total_queue < 0:
            raise ValueError("total_queue cannot be negative")
        self._queue_samples.append(float(total_queue))

    def record_signal_switch(self) -> None:
        self._switch_count += 1

    def record_ambulance_delay(self, vehicle_id: object, delay_s: float) -> None:
        if vehicle_id not in self._ambulance_ids:
            raise ValueError(f"{vehicle_id!r} is not registered as an ambulance")
        if delay_s < 0:
            raise ValueError("delay_s cannot be negative")
        self._ambulance_delay_by_id[vehicle_id] = float(delay_s)

    def calculate(self) -> EpisodeMetrics:
        waits = list(self._wait_by_id.values())
        n_arrived = len(waits)
        n_passed = len(self._passed_ids)
        n_remaining = n_arrived - n_passed
        average_wait = sum(waits) / n_arrived if n_arrived else 0.0
        worst_wait = max(waits, default=0.0)
        p95_wait = percentile(waits, 95)
        passed_per_hour = n_passed * 3600.0 / self.duration_s
        average_queue = (
            sum(self._queue_samples) / len(self._queue_samples)
            if self._queue_samples else 0.0
        )
        switches_per_hour = self._switch_count * 3600.0 / self.duration_s
        ambulance_delays = tuple(
            self._ambulance_delay_by_id[k]
            for k in sorted(self._ambulance_delay_by_id, key=str)
        )
        avg_ambulance_delay = (
            sum(ambulance_delays) / len(ambulance_delays)
            if ambulance_delays else 0.0
        )

        return EpisodeMetrics(
            vehicles_arrived=n_arrived,
            vehicles_passed=n_passed,
            vehicles_remaining=n_remaining,
            average_wait_s=average_wait,
            worst_wait_s=worst_wait,
            percentile_95_wait_s=p95_wait,
            vehicles_passed_per_hour=passed_per_hour,
            average_queue=average_queue,
            switches_per_hour=switches_per_hour,
            ambulance_delays_s=ambulance_delays,
            average_ambulance_delay_s=avg_ambulance_delay,
        )
