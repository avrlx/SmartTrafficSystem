"""Headless tabular-Q-learning training for the project simulation."""
from __future__ import annotations

import argparse
import csv
import json
from pathlib import Path
import time
from typing import Iterable

from config import EPISODE_LENGTH, GREEN_DURATION, ROADS, TIME_STEP, VEHICLE_ARRIVAL_RATE_PER_MIN
from controllers.q_learning import QLearningController
from simulation.traffic import TrafficSimulation
from training.scenarios import get_scenario


_TRAINING_SCENARIOS = ("normal", "ns-heavy", "ew-heavy", "shifting")


def calculate_reward(waiting_vehicle_seconds: float) -> float:
    """Reward the negative change in simulation wait time between decisions."""
    return -float(waiting_vehicle_seconds)


def _wait_total(simulation: TrafficSimulation) -> float:
    metrics = simulation.get_metrics()
    return metrics["average_vehicle_wait"] * metrics["total_vehicles_arrived"]


def run_episode(agent: QLearningController, *, seed: int, duration_s: float, explore: bool = True,
                scenario_name: str | None = None) -> dict[str, float | int]:
    """Run one episode through the real simulation's safe request interface."""
    if scenario_name is None:
        probability = VEHICLE_ARRIVAL_RATE_PER_MIN * TIME_STEP / 60.0
        simulation = TrafficSimulation(seed=seed, arrival_probabilities={road: probability for road in ROADS})
    else:
        schedule = get_scenario(scenario_name, duration_s=duration_s).generate_schedule(seed)
        simulation = TrafficSimulation(seed=seed, arrival_schedule=schedule)
    state, reward_total, decisions, requested_axis = simulation.get_state(), 0.0, 0, None
    steps, block_steps = round(duration_s / TIME_STEP), max(1, round(GREEN_DURATION / TIME_STEP))
    for step in range(steps):
        if step % block_steps == 0:
            requested_axis, start_state, start_wait = agent.choose_next_axis(state, explore=explore), state, _wait_total(simulation)
            decisions += 1
        simulation.step(requested_axis=requested_axis)
        if (step + 1) % block_steps == 0 or step + 1 == steps:
            state = simulation.get_state()
            reward = calculate_reward(_wait_total(simulation) - start_wait)
            # Learn the requested action, not the old signal axis retained while
            # yellow/all-red clearance is in progress.
            agent.update(start_state, requested_axis, reward, state, terminal=step + 1 == steps)
            reward_total += reward
    metrics = simulation.get_metrics()
    return {"reward": reward_total, "average_wait_s": metrics["average_vehicle_wait"],
            "average_ambulance_delay_s": metrics["average_ambulance_delay"],
            "ambulances_arrived": metrics["ambulances_arrived"], "ambulances_passed": metrics["ambulances_passed"],
            "epsilon": agent.epsilon, "visited_states": len(agent.state_visits), "decisions": decisions}


def train(episodes: int = 500, seed: int = 42, duration_s: float = EPISODE_LENGTH,
          output_path: str | Path = "training/q_table.json", history_path: str | Path = "training/training_history.csv",
          snapshot_dir: str | Path | None = "training/snapshots", resume: str | Path | None = None,
          epsilon: float = 1.0, min_epsilon: float = 0.05,
          snapshot_episodes: Iterable[int] = (0, 50, 200), checkpoint_every: int = 50,
          summary_path: str | Path | None = None) -> tuple[QLearningController, list[dict[str, float | int]]]:
    """Train, write CSV history, and save final/scheduled Q-table snapshots."""
    if episodes < 1 or duration_s <= 0:
        raise ValueError("episodes and duration_s must be positive")
    agent = QLearningController(epsilon=epsilon, min_epsilon=min_epsilon, seed=seed)
    if resume is not None:
        agent.load(resume)
    if checkpoint_every < 1:
        raise ValueError("checkpoint_every must be positive")
    snapshot_path, checkpoints = (Path(snapshot_dir) if snapshot_dir else None), set(snapshot_episodes)
    if snapshot_path and 0 in checkpoints:
        agent.save(snapshot_path / "episode_0.json")
    history: list[dict[str, float | int]] = []
    started_at = time.monotonic()
    for episode in range(1, episodes + 1):
        record = run_episode(agent, seed=seed + episode - 1, duration_s=duration_s,
                             scenario_name=_TRAINING_SCENARIOS[(episode - 1) % len(_TRAINING_SCENARIOS)])
        if epsilon > 0:
            agent.decay_epsilon(episode / episodes)
        record = {"episode": episode, **record, "epsilon": agent.epsilon}
        history.append(record)
        if snapshot_path and (episode in checkpoints or episode % checkpoint_every == 0):
            agent.save(snapshot_path / f"episode_{episode}.json")
        if episode == episodes or episode % max(1, episodes // 10) == 0:
            print(_progress_line(episode, episodes, agent, record))
    agent.save(output_path)
    if snapshot_path:
        agent.save(snapshot_path / "final.json")
    _write_history(history_path, history)
    _write_summary(summary_path or Path(output_path).with_name("training_summary.json"), agent, history,
                   episodes, duration_s, output_path, history_path, seed=seed, elapsed_s=time.monotonic() - started_at)
    return agent, history


def _write_history(path: str | Path, history: list[dict[str, float | int]]) -> None:
    output = Path(path)
    output.parent.mkdir(parents=True, exist_ok=True)
    with output.open("w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, fieldnames=("episode", "reward", "average_wait_s", "average_ambulance_delay_s",
                                                   "ambulances_arrived", "ambulances_passed", "epsilon",
                                                   "visited_states", "decisions"))
        writer.writeheader()
        writer.writerows(history)


def _progress_line(episode: int, total: int, agent: QLearningController, record: dict[str, float | int]) -> str:
    coverage = 100.0 * len(agent.state_visits) / agent.POSSIBLE_STATES
    return (f"Episode {episode}/{total} ({100 * episode / total:.0f}%) | epsilon {agent.epsilon:.3f} | "
            f"states {len(agent.state_visits)}/{agent.POSSIBLE_STATES} ({coverage:.0f}%) | "
            f"avg wait {float(record['average_wait_s']):.2f}s")


def _write_summary(path: str | Path, agent: QLearningController, history: list[dict[str, float | int]],
                   episodes: int, duration_s: float, output_path: str | Path, history_path: str | Path,
                   *, seed: int, elapsed_s: float) -> None:
    """Persist only facts verified from the final model and training history."""
    model_path = Path(output_path)
    verifier = QLearningController(epsilon=0)
    verifier.load(model_path)
    sample_states = (
        {"ns_queue": 0, "ew_queue": 0, "current_green": "NS"},
        {"ns_queue": 4, "ew_queue": 8, "current_green": "EW"},
        {"ns_queue": 14, "ew_queue": 1, "current_green": "NS"},
    )
    deterministic = all(
        verifier.choose_next_axis(state, explore=False) == verifier.choose_next_axis(state, explore=False)
        for state in sample_states
    )
    output = Path(path)
    output.parent.mkdir(parents=True, exist_ok=True)
    summary = {
        "status": "complete",
        "episodes_completed": episodes,
        "total_episodes": episodes,
        "duration_per_episode_s": duration_s,
        "configuration": {
            "seed": seed,
            "scenarios": list(_TRAINING_SCENARIOS),
            "learning_rate": agent.alpha,
            "discount_factor": agent.gamma,
            "minimum_epsilon": agent.min_epsilon,
            "state_encoding": agent.STATE_ENCODING,
        },
        "elapsed_wall_time_s": elapsed_s,
        "final_epsilon": agent.epsilon,
        "states_visited": len(agent.state_visits),
        "total_possible_states": agent.POSSIBLE_STATES,
        "state_visitation_percent": 100 * len(agent.state_visits) / agent.POSSIBLE_STATES,
        "state_action_pairs_explored": len(agent.action_visits),
        "q_table_path": str(model_path),
        "history_path": str(history_path),
        "final_average_wait_s": float(history[-1]["average_wait_s"]),
        "final_average_ambulance_delay_s": float(history[-1]["average_ambulance_delay_s"]),
        "model_loaded": verifier.q_table == agent.q_table,
        "deterministic_inference": deterministic,
        "exploration_disabled_for_verification": verifier.epsilon == 0,
    }
    with output.open("w", encoding="utf-8") as file:
        json.dump(summary, file, indent=2, sort_keys=True)


def main() -> None:
    parser = argparse.ArgumentParser(description="Train the Smart Traffic Q-learning controller headlessly.")
    parser.add_argument("--episodes", type=int, default=500)
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--duration", type=float, default=EPISODE_LENGTH, help="episode duration in simulated seconds")
    parser.add_argument("--output", default="training/q_table.json")
    parser.add_argument("--history", default="training/training_history.csv")
    parser.add_argument("--snapshots", default="training/snapshots")
    parser.add_argument("--resume")
    parser.add_argument("--epsilon", type=float, default=1.0)
    parser.add_argument("--min-epsilon", type=float, default=0.05)
    parser.add_argument("--checkpoint-every", type=int, default=50)
    parser.add_argument("--summary")
    args = parser.parse_args()
    _, history = train(args.episodes, args.seed, args.duration, args.output, args.history, args.snapshots,
                       args.resume, args.epsilon, args.min_epsilon,
                       checkpoint_every=args.checkpoint_every, summary_path=args.summary)
    print(f"Training complete: {args.episodes}/{args.episodes} episodes; final reward: {history[-1]['reward']:.2f}")


if __name__ == "__main__":
    main()
