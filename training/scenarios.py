"""Deterministic traffic scenario and arrival-schedule generator.

Rates are vehicles/minute/road. These are provisional starter rates; calibrate
against the simulated capacity before using them for official evaluation.

Only Python standard-library modules are used.
"""
from __future__ import annotations

from dataclasses import dataclass
import random
from typing import Dict, Iterable, List, Tuple

ROADS = ("N", "S", "E", "W")


@dataclass(frozen=True)
class Arrival:
    """One vehicle scheduled to enter a road."""
    time_s: float
    road: str
    is_ambulance: bool = False


@dataclass(frozen=True)
class Scenario:
    """Scenario description with per-road arrival rates in vehicles/minute."""
    name: str
    rates_vpm: Dict[str, float]
    duration_s: int = 1200
    time_step_s: float = 0.5
    change_at_s: int | None = None
    rates_after_vpm: Dict[str, float] | None = None
    surge_start_s: int | None = None
    surge_end_s: int | None = None
    surge_rates_vpm: Dict[str, float] | None = None

    def _rates_at(self, time_s: float) -> Dict[str, float]:
        if (
            self.change_at_s is not None
            and self.rates_after_vpm is not None
            and time_s >= self.change_at_s
        ):
            rates = self.rates_after_vpm
        else:
            rates = self.rates_vpm

        if (
            self.surge_start_s is not None
            and self.surge_end_s is not None
            and self.surge_rates_vpm is not None
            and self.surge_start_s <= time_s < self.surge_end_s
        ):
            rates = self.surge_rates_vpm

        return rates

    def generate_schedule(self, seed: int) -> List[Arrival]:
        """Generate a deterministic schedule using Bernoulli arrivals.

        A separate schedule should be generated once and reused for every
        controller in a fair comparison.
        """
        rng = random.Random(seed)
        schedule: List[Arrival] = []
        steps = int(self.duration_s / self.time_step_s)

        for step in range(steps):
            time_s = step * self.time_step_s
            rates = self._rates_at(time_s)
            for road in ROADS:
                rate = max(0.0, float(rates.get(road, 0.0)))
                probability = min(1.0, rate * self.time_step_s / 60.0)
                if rng.random() < probability:
                    schedule.append(Arrival(time_s=time_s, road=road))

        return schedule


def _balanced(rate: float) -> Dict[str, float]:
    return {road: rate for road in ROADS}


def get_scenario(
    name: str,
    duration_s: int = 1200,
    time_step_s: float = 0.5,
) -> Scenario:
    """Return one of the seven project's named scenarios.

    Provisional values: low=3, normal=8, heavy=14 vehicles/minute/road.
    These must be calibrated against the implemented simulation's capacity.
    """
    name = name.strip().lower().replace("_", "-")

    if name == "low":
        return Scenario("Low balanced", _balanced(3), duration_s, time_step_s)
    if name == "normal":
        return Scenario("Normal balanced", _balanced(8), duration_s, time_step_s)
    if name == "heavy":
        return Scenario("Heavy balanced", _balanced(14), duration_s, time_step_s)
    if name in ("ns-heavy", "north-south-heavy"):
        return Scenario(
            "NS-heavy",
            {"N": 14, "S": 14, "E": 3, "W": 3},
            duration_s,
            time_step_s,
        )
    if name in ("ew-heavy", "east-west-heavy"):
        return Scenario(
            "EW-heavy",
            {"N": 3, "S": 3, "E": 14, "W": 14},
            duration_s,
            time_step_s,
        )
    if name == "shifting":
        return Scenario(
            "Shifting",
            {"N": 14, "S": 14, "E": 3, "W": 3},
            duration_s,
            time_step_s,
            change_at_s=duration_s // 2,
            rates_after_vpm={"N": 3, "S": 3, "E": 14, "W": 14},
        )
    if name == "surge":
        surge_start = duration_s // 3
        surge_end = min(duration_s, surge_start + duration_s // 4)
        return Scenario(
            "Surge",
            _balanced(8),
            duration_s,
            time_step_s,
            surge_start_s=surge_start,
            surge_end_s=surge_end,
            surge_rates_vpm=_balanced(18),
        )

    raise ValueError(
        f"Unknown scenario {name!r}. Choose low, normal, heavy, ns-heavy, "
        "ew-heavy, shifting, or surge."
    )


def generate_schedule(
    scenario_name: str,
    seed: int,
    duration_s: int = 1200,
    time_step_s: float = 0.5,
) -> List[Arrival]:
    """Convenience function for callers that want a named scenario."""
    return get_scenario(scenario_name, duration_s, time_step_s).generate_schedule(seed)


if __name__ == "__main__":
    schedule = generate_schedule("ns-heavy", seed=7)
    print(f"Generated {len(schedule)} arrivals")
    print(schedule[:10])
