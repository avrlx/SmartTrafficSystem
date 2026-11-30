"""Seeded, precomputed traffic schedules for fair controller evaluation.

Road keys deliberately retain the compact ``N/S/E/W`` form used by the
original scenario API. ``TrafficSimulation`` accepts both those keys and its
public ``North/South/East/West`` names.
"""
from __future__ import annotations

from dataclasses import dataclass
import random
from typing import Mapping

from config import AMBULANCE_ARRIVAL_INTERVAL_S, AMBULANCE_ARRIVAL_START_S, AMBULANCE_PROBABILITY, TIME_STEP

ROADS = ("N", "S", "E", "W")
SCENARIO_NAMES = ("low", "normal", "heavy", "ns-heavy", "ew-heavy", "shifting", "surge")
# Measured 30 Nov 2026: fixed-timer, ambulance-free saturated 1,200 s run =
# 556 departures = 27.8 vehicles/minute. Re-run calibration if physics changes.
CALIBRATED_CAPACITY_VPM = 27.8


@dataclass(frozen=True, order=True)
class Arrival:
    time_s: float
    road: str
    is_ambulance: bool = False


@dataclass(frozen=True)
class Scenario:
    name: str
    rates_vpm: Mapping[str, float]
    duration_s: float = 1200
    time_step_s: float = TIME_STEP
    change_at_s: float | None = None
    rates_after_vpm: Mapping[str, float] | None = None
    surge_start_s: float | None = None
    surge_end_s: float | None = None
    surge_rates_vpm: Mapping[str, float] | None = None
    ambulance_probability: float = AMBULANCE_PROBABILITY
    ambulance_interval_s: float | None = AMBULANCE_ARRIVAL_INTERVAL_S
    ambulance_start_s: float = AMBULANCE_ARRIVAL_START_S

    def __post_init__(self):
        if self.duration_s <= 0 or self.time_step_s <= 0:
            raise ValueError("duration_s and time_step_s must be positive")
        if not 0 <= self.ambulance_probability <= 1:
            raise ValueError("ambulance_probability must be between zero and one")
        if self.ambulance_interval_s is not None and self.ambulance_interval_s <= 0:
            raise ValueError("ambulance_interval_s must be positive or None")
        if self.ambulance_start_s < 0:
            raise ValueError("ambulance_start_s cannot be negative")
        for rates in (self.rates_vpm, self.rates_after_vpm, self.surge_rates_vpm):
            if rates is not None and (set(rates) - set(ROADS) or any(float(v) < 0 for v in rates.values())):
                raise ValueError("rates must be non-negative and use N, S, E, W")

    def _rates_at(self, time_s: float) -> Mapping[str, float]:
        rates = self.rates_after_vpm if self.change_at_s is not None and self.rates_after_vpm and time_s >= self.change_at_s else self.rates_vpm
        if self.surge_start_s is not None and self.surge_end_s is not None and self.surge_rates_vpm and self.surge_start_s <= time_s < self.surge_end_s:
            rates = self.surge_rates_vpm
        return rates

    def generate_schedule(self, seed: int) -> list[Arrival]:
        """Return all arrivals before simulation begins; no controller sees it."""
        rng, schedule = random.Random(seed), []
        for step in range(round(self.duration_s / self.time_step_s)):
            time_s, rates = step * self.time_step_s, self._rates_at(step * self.time_step_s)
            for road in ROADS:
                if rng.random() < min(1.0, float(rates.get(road, 0)) * self.time_step_s / 60):
                    schedule.append(Arrival(time_s, road, rng.random() < self.ambulance_probability))
        # This independent seeded stream keeps emergency events identical for
        # every controller without making them depend on ordinary arrivals.
        if self.ambulance_interval_s is not None:
            emergency_rng = random.Random(f"ambulance:{seed}:{self.name}")
            time_s = self.ambulance_start_s
            while time_s < self.duration_s:
                schedule.append(Arrival(time_s, emergency_rng.choice(ROADS), True))
                time_s += self.ambulance_interval_s
        schedule.sort()
        return schedule


def _balanced(total_vpm: float) -> dict[str, float]:
    return {road: total_vpm / 4 for road in ROADS}


def _uneven(busy_axis: str, capacity_vpm: float) -> dict[str, float]:
    busy, quiet = capacity_vpm * 0.80 / 2, capacity_vpm * 0.20 / 2
    return {road: busy if road in busy_axis else quiet for road in ROADS}


def get_scenario(name: str, duration_s: float = 1200, time_step_s: float = TIME_STEP,
                 *, capacity_vpm: float = CALIBRATED_CAPACITY_VPM,
                 ambulance_probability: float = AMBULANCE_PROBABILITY) -> Scenario:
    """Build a named scenario from the measured total-junction capacity."""
    key = name.strip().lower().replace("_", "-").replace(" ", "-")
    if capacity_vpm <= 0:
        raise ValueError("capacity_vpm must be positive")
    common = {"duration_s": duration_s, "time_step_s": time_step_s, "ambulance_probability": ambulance_probability}
    if key in ("low", "low-balanced"):
        return Scenario("Low balanced", _balanced(capacity_vpm * .20), **common)
    if key in ("normal", "normal-balanced", "rush-hour"):
        return Scenario("Normal balanced", _balanced(capacity_vpm * .45), **common)
    if key in ("heavy", "heavy-balanced"):
        return Scenario("Heavy balanced", _balanced(capacity_vpm * .85), **common)
    if key in ("ns-heavy", "north-south-heavy"):
        return Scenario("NS-heavy", _uneven("NS", capacity_vpm), **common)
    if key in ("ew-heavy", "east-west-heavy"):
        return Scenario("EW-heavy", _uneven("EW", capacity_vpm), **common)
    if key == "shifting":
        return Scenario("Shifting", _uneven("NS", capacity_vpm), change_at_s=duration_s / 2,
                        rates_after_vpm=_uneven("EW", capacity_vpm), **common)
    if key == "surge":
        start, end = duration_s / 3, duration_s * 7 / 12
        return Scenario("Surge", _balanced(capacity_vpm * .45), surge_start_s=start, surge_end_s=end,
                        surge_rates_vpm=_balanced(capacity_vpm * .85), **common)
    raise ValueError(f"Unknown scenario {name!r}. Choose {', '.join(SCENARIO_NAMES)}.")


def generate_schedule(scenario_name: str, seed: int, duration_s: float = 1200,
                      time_step_s: float = TIME_STEP, **kwargs) -> list[Arrival]:
    return get_scenario(scenario_name, duration_s, time_step_s, **kwargs).generate_schedule(seed)
