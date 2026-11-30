"""Small, deterministic tabular Q-learning controller."""
from __future__ import annotations

import json
from math import isfinite
from pathlib import Path
import random
from typing import Mapping

from controllers.smart_rule import SmartRuleController


class QLearningController:
    """Choose the next eligible green axis using a 50-state Q-table."""

    ACTIONS = ("NS", "EW")
    STATE_ENCODING = "ns_queue_level,ew_queue_level,current_green(0=NS,1=EW)"
    QUEUE_BOUNDARIES = (1, 4, 8, 13)
    # Version 2 stores values learned against the selected action, rather than
    # the outgoing green axis retained through signal clearance.
    FORMAT_VERSION = 2
    POSSIBLE_STATES = 50

    def __init__(self, learning_rate: float = 0.1, discount_factor: float = 0.9,
                 epsilon: float = 1.0, min_epsilon: float = 0.05, seed: int | None = None):
        if not 0 < learning_rate <= 1 or not 0 <= discount_factor <= 1:
            raise ValueError("learning_rate must be in (0, 1] and discount_factor in [0, 1]")
        if not 0 <= min_epsilon <= 1 or not 0 <= epsilon <= 1:
            raise ValueError("epsilon values must be in [0, 1]")
        self.alpha = float(learning_rate)
        self.gamma = float(discount_factor)
        self.epsilon = float(epsilon)
        self.initial_epsilon = 1.0 if epsilon == 0 else float(epsilon)
        self.min_epsilon = float(min_epsilon)
        self.rng = random.Random(seed)
        self.q_table: dict[tuple[int, int, int], dict[str, float]] = {}
        self.state_visits: dict[tuple[int, int, int], int] = {}
        self.action_visits: dict[tuple[tuple[int, int, int], str], int] = {}
        self.fallback = SmartRuleController()
        self.last_decision_source = "uninitialized"

    @classmethod
    def queue_level(cls, queue: object) -> int:
        """Map queues to 0: 0--1, 1: 2--4, 2: 5--8, 3: 9--13, 4: 14+."""
        try:
            value = float(queue)
        except (TypeError, ValueError):
            return 0
        if not isfinite(value) or value <= 1:
            return 0
        for level, boundary in enumerate(cls.QUEUE_BOUNDARIES[1:], start=1):
            if value <= boundary:
                return level
        return 4

    def get_state(self, state: Mapping[str, object]) -> tuple[int, int, int]:
        """Encode a simulation state. Missing queue data is treated as empty."""
        if not isinstance(state, Mapping):
            raise ValueError("state must be a mapping")
        current_green = state.get("current_green", state.get("green_axis", "NS"))
        if current_green not in self.ACTIONS:
            raise ValueError("current_green must be NS or EW")
        return (self.queue_level(state.get("ns_queue", 0)), self.queue_level(state.get("ew_queue", 0)),
                0 if current_green == "NS" else 1)

    def _get_q_values(self, encoded_state: tuple[int, int, int]) -> dict[str, float]:
        return self.q_table.setdefault(encoded_state, {action: 0.0 for action in self.ACTIONS})

    def choose_next_axis(self, state: Mapping[str, object], explore: bool = True) -> str:
        """Return an epsilon-greedy action; tied greedy values prefer NS."""
        try:
            encoded_state = self.get_state(state)
        except ValueError:
            self.last_decision_source = "invalid-state fallback"
            return "NS"
        if not explore and encoded_state not in self.q_table:
            self.last_decision_source = "unvisited-state fallback"
            return self.fallback.choose_next_axis(dict(state))
        q_values = self._get_q_values(encoded_state) if explore else self.q_table[encoded_state]
        self.state_visits[encoded_state] = self.state_visits.get(encoded_state, 0) + 1
        if explore and self.rng.random() < self.epsilon:
            self.last_decision_source = "exploration"
            return self.rng.choice(self.ACTIONS)
        action = max(self.ACTIONS, key=lambda action: (q_values[action], -self.ACTIONS.index(action)))
        if not explore:
            fallback_action = self.fallback.choose_next_axis(dict(state))
            try:
                queue_difference = abs(float(state.get("ns_queue", 0)) - float(state.get("ew_queue", 0)))
            except (TypeError, ValueError):
                queue_difference = 0.0
            if queue_difference > self.fallback.margin and action != fallback_action:
                self.last_decision_source = "queue guardrail"
                return fallback_action
        self.last_decision_source = "q-table"
        return action

    def update(self, state: Mapping[str, object], action: str, reward: float,
               next_state: Mapping[str, object] | None = None, terminal: bool = False) -> bool:
        """Apply a Q-learning update, returning False when supplied data is unusable."""
        if action not in self.ACTIONS:
            raise ValueError("Action must be NS or EW")
        try:
            reward = float(reward)
            current_encoded = self.get_state(state)
            next_encoded = self.get_state(next_state) if not terminal else None
        except (TypeError, ValueError):
            return False
        if not isfinite(reward):
            return False
        current_q = self._get_q_values(current_encoded)
        key = (current_encoded, action)
        self.action_visits[key] = self.action_visits.get(key, 0) + 1
        best_next_value = 0.0 if terminal else max(self._get_q_values(next_encoded).values())
        current_q[action] += self.alpha * (reward + self.gamma * best_next_value - current_q[action])
        return True

    def decay_epsilon(self, progress: float) -> float:
        """Linearly decay epsilon to its floor during the first 70% of training."""
        fraction = min(max(0.0, min(1.0, float(progress))) / 0.70, 1.0)
        self.epsilon = self.initial_epsilon - fraction * (self.initial_epsilon - self.min_epsilon)
        return self.epsilon

    def reset_table(self) -> None:
        self.q_table.clear()
        self.state_visits.clear()
        self.action_visits.clear()

    def save(self, filepath: str | Path = "q_table.json") -> None:
        """Save a validated, human-readable Q-table and compatible metadata."""
        path = Path(filepath)
        path.parent.mkdir(parents=True, exist_ok=True)
        table = {",".join(map(str, state)): {action: values[action] for action in self.ACTIONS}
                 for state, values in sorted(self.q_table.items())}
        data = {"format_version": self.FORMAT_VERSION, "state_encoding": self.STATE_ENCODING,
                "actions": list(self.ACTIONS),
                "parameters": {"learning_rate": self.alpha, "discount_factor": self.gamma,
                               "epsilon": self.epsilon, "min_epsilon": self.min_epsilon}, "q_table": table}
        with path.open("w", encoding="utf-8") as file:
            json.dump(data, file, indent=2, sort_keys=True)

    def load(self, filepath: str | Path = "q_table.json") -> None:
        """Load a compatible table atomically; bad files leave this agent unchanged."""
        try:
            with Path(filepath).open(encoding="utf-8") as file:
                data = json.load(file)
            if not isinstance(data, dict):
                raise ValueError("Q-table file must contain an object")
            table = data.get("q_table", data)  # Legacy plain-table format remains readable.
            if "q_table" in data and (data.get("format_version") != self.FORMAT_VERSION
                                      or data.get("state_encoding") != self.STATE_ENCODING
                                      or data.get("actions") != list(self.ACTIONS)):
                raise ValueError("incompatible Q-table metadata")
            if not isinstance(table, dict):
                raise ValueError("q_table must be an object")
            parsed: dict[tuple[int, int, int], dict[str, float]] = {}
            for key, values in table.items():
                try:
                    state = tuple(int(value) for value in key.split(","))
                except (AttributeError, ValueError) as error:
                    raise ValueError("invalid Q-table state key") from error
                if len(state) != 3 or not all(0 <= value <= 4 for value in state[:2]) or state[2] not in (0, 1):
                    raise ValueError("invalid Q-table state")
                if not isinstance(values, dict) or set(values) != set(self.ACTIONS):
                    raise ValueError("invalid Q-table actions")
                parsed[state] = {action: float(values[action]) for action in self.ACTIONS}
                if not all(isfinite(value) for value in parsed[state].values()):
                    raise ValueError("Q-table values must be finite")
        except (OSError, json.JSONDecodeError, TypeError, ValueError) as error:
            raise ValueError(f"could not load Q-table: {error}") from error
        self.q_table = parsed
