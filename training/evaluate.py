"""Headless, schedule-fed evaluation shared by every traffic controller."""
from __future__ import annotations

import argparse
import csv
from dataclasses import asdict, dataclass
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
from typing import Iterable

from config import EPISODE_LENGTH, GREEN_DURATION, ROADS, TIME_STEP
from controllers.fixed_timer import FixedTimerController
from controllers.q_learning import QLearningController
from controllers.smart_rule import SmartRuleAmbulanceOverride, SmartRuleController
from controllers.tuned_timer import TunedTimerController
from simulation.traffic import TrafficSimulation
from training.metrics import EpisodeMetrics, MetricsCollector
from training.scenarios import Arrival, SCENARIO_NAMES, Scenario, get_scenario

TRAINING_SEEDS = tuple(range(1000, 1100))
TUNING_SEEDS = tuple(range(2000, 2020))
LOCKED_TEST_SEEDS = tuple(range(3000, 3050))
# Changes to vehicle motion invalidate comparisons with older simulation runs.
SIMULATION_REVISION = "v2.3-fixed-no-ambulance-preempt"


@dataclass(frozen=True)
class EvaluationResult:
    controller_name: str
    controller_version: str
    scenario_name: str
    seed: int
    episode_duration_s: float
    schedule: tuple[Arrival, ...]
    metrics: EpisodeMetrics

    def csv_row(self) -> dict[str, object]:
        row = asdict(self.metrics)
        row["ambulance_delays_s"] = json.dumps(row["ambulance_delays_s"])
        return {
            "controller": self.controller_name, "controller_version": self.controller_version,
            "scenario": self.scenario_name, "seed": self.seed,
            "episode_duration_s": self.episode_duration_s, **row,
        }


def controller_version(controller: object) -> str:
    """A compact, reproducible controller and simulation configuration."""
    values = {key: value for key, value in vars(controller).items()
              if key not in {"rng", "q_table", "state_visits", "smart_rule"}
              and isinstance(value, (str, int, float, bool, type(None)))}
    values["simulation_revision"] = SIMULATION_REVISION
    if hasattr(controller, "smart_rule"):
        values["margin"] = controller.smart_rule.margin
    if isinstance(controller, QLearningController):
        table = {",".join(map(str, state)): actions for state, actions in controller.q_table.items()}
        encoded = json.dumps(table, sort_keys=True, separators=(",", ":"))
        values["q_table_sha256"] = hashlib.sha256(encoded.encode()).hexdigest()
    return json.dumps(values, sort_keys=True, separators=(",", ":"))


def ambulance_baseline_s() -> float:
    """Measure, rather than assume, empty-road ambulance crossing time once."""
    simulation = TrafficSimulation(arrival_schedule=[Arrival(0, "N", True)])
    while not simulation.last_departed:
        simulation.step()
    return simulation.time


def measure_capacity_vpm(duration_s: float = EPISODE_LENGTH) -> float:
    """Measure fixed-timer saturated capacity with no ambulance preemption."""
    schedule = [Arrival(step * TIME_STEP, road[0])
                for step in range(round(duration_s / TIME_STEP)) for road in ROADS]
    simulation, controller = TrafficSimulation(arrival_schedule=schedule, ambulance_priority=False), FixedTimerController()
    for step in range(round(duration_s / TIME_STEP)):
        requested = controller.choose_next_axis(simulation.get_state()) if step % round(GREEN_DURATION / TIME_STEP) == 0 else None
        simulation.step(requested)
    return simulation.total_vehicles_passed * 60.0 / duration_s


def _choose(controller: object, state: dict) -> str:
    if isinstance(controller, QLearningController):
        return controller.choose_next_axis(state, explore=False)
    return controller.choose_next_axis(state)


def evaluate(controller: object, scenario: Scenario | str, seed: int, duration_s: float | None = None,
             *, save_to: str | Path | None = None) -> EvaluationResult:
    """Run one fixed-step, precomputed episode; controller receives state only."""
    if isinstance(scenario, str):
        scenario = get_scenario(scenario, duration_s or EPISODE_LENGTH)
    duration_s = scenario.duration_s if duration_s is None else duration_s
    if duration_s <= 0:
        raise ValueError("duration_s must be positive")
    if hasattr(controller, "reset"):
        controller.reset()
    version = controller_version(controller)
    schedule = tuple(item for item in scenario.generate_schedule(seed) if item.time_s < duration_s)
    simulation = TrafficSimulation(seed=seed, arrival_schedule=schedule,
                                   ambulance_priority=not isinstance(controller, FixedTimerController))
    collector, arrivals = MetricsCollector(duration_s), {}
    baseline = ambulance_baseline_s()
    requested_axis, last_switches = None, 0
    block_steps = max(1, round(GREEN_DURATION / TIME_STEP))

    for step in range(round(duration_s / TIME_STEP)):
        if step % block_steps == 0:
            requested_axis = _choose(controller, simulation.get_state())
        simulation.step(requested_axis=requested_axis)
        for vehicle in simulation.last_arrivals:
            collector.register_vehicle(vehicle.vehicle_id, ambulance=vehicle.is_ambulance)
            arrivals[vehicle.vehicle_id] = vehicle.arrival_time
        for vehicle in simulation.last_departed:
            collector.set_vehicle_wait(vehicle.vehicle_id, vehicle.wait_time)
            collector.mark_passed(vehicle.vehicle_id)
            if vehicle.is_ambulance:
                collector.record_ambulance_delay(vehicle.vehicle_id, max(0.0, simulation.time - arrivals[vehicle.vehicle_id] - baseline))
        collector.record_queue(sum(road.queue_count() for road in simulation.roads.values()))
        while last_switches < simulation.signal.switches:
            collector.record_signal_switch()
            last_switches += 1

    for road in simulation.roads.values():
        for vehicle in road.all_vehicles():
            collector.set_vehicle_wait(vehicle.vehicle_id, vehicle.wait_time)
            if vehicle.is_ambulance:
                collector.record_ambulance_delay(vehicle.vehicle_id, max(0.0, simulation.time - arrivals[vehicle.vehicle_id] - baseline))
    result = EvaluationResult(type(controller).__name__, version, scenario.name,
                              seed, duration_s, schedule, collector.calculate())
    if save_to is not None:
        append_result(result, save_to)
    return result


CSV_FIELDS = ("timestamp", "controller", "controller_version", "scenario", "seed", "episode_duration_s",
              "average_wait_s", "worst_wait_s", "percentile_95_wait_s", "vehicles_passed_per_hour",
              "vehicles_remaining", "average_queue", "switches_per_hour", "average_ambulance_delay_s",
              "vehicles_arrived", "vehicles_passed", "ambulance_delays_s")


def append_result(result: EvaluationResult, path: str | Path = "results/evaluations.csv") -> bool:
    """Append a real result once; return False when that experiment is already logged."""
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    row = result.csv_row()
    keys = ("controller", "controller_version", "scenario", "seed", "episode_duration_s")
    existing = []
    if path.exists():
        with path.open(newline="", encoding="utf-8") as file:
            existing = list(csv.DictReader(file))
    if any(all(str(old.get(key)) == str(row[key]) for key in keys) for old in existing):
        return False
    with path.open("a", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, fieldnames=CSV_FIELDS)
        if not existing:
            writer.writeheader()
        writer.writerow({"timestamp": datetime.now(timezone.utc).isoformat(), **row})
    return True


CONTROLLERS = {
    "fixed": FixedTimerController, "tuned": TunedTimerController, "smart": SmartRuleController,
    "ambulance": SmartRuleAmbulanceOverride,
}


def q_learning_controller(model_path: str | Path = "training/q_table.json") -> QLearningController:
    """Load the local exhibition model when present; otherwise remain explicit zero-table baseline."""
    controller, path = QLearningController(epsilon=0), Path(model_path)
    if path.exists():
        controller.load(path)
    return controller


CONTROLLERS["q-learning"] = q_learning_controller


def evaluate_tuning(scenarios: Iterable[str] = ("low", "normal", "heavy", "ns-heavy", "ew-heavy", "shifting", "surge"),
                    controllers: Iterable[str] = CONTROLLERS, output: str | Path = "results/tuning_v2_1.csv") -> list[EvaluationResult]:
    """Evaluate all baseline controllers on exactly the 20 public tuning seeds."""
    results = []
    for name in controllers:
        for scenario in scenarios:
            for seed in TUNING_SEEDS:
                results.append(evaluate(CONTROLLERS[name](), scenario, seed, save_to=output))
    return results


def main() -> None:
    parser = argparse.ArgumentParser(description="Run reproducible tuning evaluations (never locked seeds).")
    parser.add_argument("--scenario", choices=("all", *SCENARIO_NAMES), default="normal")
    parser.add_argument("--controller", choices=("all", *CONTROLLERS), default="all")
    parser.add_argument("--output", default="results/tuning_v2_1.csv")
    parser.add_argument("--calibrate", action="store_true", help="print the ambulance-free saturated capacity and exit")
    args = parser.parse_args()
    if args.calibrate:
        print(f"{measure_capacity_vpm():.1f} vehicles/minute")
        return
    scenarios = SCENARIO_NAMES if args.scenario == "all" else (args.scenario,)
    controllers = CONTROLLERS if args.controller == "all" else (args.controller,)
    evaluate_tuning(scenarios, controllers, args.output)


if __name__ == "__main__":
    main()
