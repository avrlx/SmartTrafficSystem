import random


class QLearningController:
    ACTIONS = ("NS", "EW")

    def __init__(
        self,
        learning_rate=0.1,
        discount_factor=0.9,
        epsilon=1.0,
        min_epsilon=0.05,
    ):
        self.alpha = learning_rate
        self.gamma = discount_factor
        self.epsilon = epsilon
        self.min_epsilon = min_epsilon

        # 5 NS queue levels × 5 EW queue levels × 2 green axes = 50 states
        self.q_table = {}

    @staticmethod
    def queue_level(queue):
        if queue <= 1:
            return 0
        elif queue <= 4:
            return 1
        elif queue <= 8:
            return 2
        elif queue <= 13:
            return 3
        else:
            return 4

    def get_state(self, state):
        ns_level = self.queue_level(state["ns_queue"])
        ew_level = self.queue_level(state["ew_queue"])

        current_green = state["current_green"]

        if current_green not in self.ACTIONS:
            raise ValueError("current_green must be NS or EW")

        green_index = 0 if current_green == "NS" else 1

        return (ns_level, ew_level, green_index)

    def _get_q_values(self, encoded_state):
        if encoded_state not in self.q_table:
            self.q_table[encoded_state] = {
                action: 0.0 for action in self.ACTIONS
            }

        return self.q_table[encoded_state]

    def choose_next_axis(self, state, explore=True):
        encoded_state = self.get_state(state)
        q_values = self._get_q_values(encoded_state)

        # Exploration: try a random action
        if explore and random.random() < self.epsilon:
            return random.choice(self.ACTIONS)

        # Exploitation: choose the action with the highest Q-value
        max_value = max(q_values.values())

        best_actions = [
            action for action, value in q_values.items()
            if value == max_value
        ]

        # Random tie-breaking
        return random.choice(best_actions)

    def update(self, state, action, reward, next_state):
        if action not in self.ACTIONS:
            raise ValueError("Action must be NS or EW")

        current_encoded = self.get_state(state)
        next_encoded = self.get_state(next_state)

        current_q = self._get_q_values(current_encoded)
        next_q = self._get_q_values(next_encoded)

        old_value = current_q[action]
        best_next_value = max(next_q.values())

        # Q-learning update
        new_value = old_value + self.alpha * (
            reward + self.gamma * best_next_value - old_value
        )

        current_q[action] = new_value

    def decay_epsilon(self, progress):
        """
        progress ranges from 0.0 to 1.0.
        Exploration decays during the first 70% of training.
        """

        progress = max(0.0, min(1.0, progress))
        decay_end = 0.70

        if progress >= decay_end:
            self.epsilon = self.min_epsilon
            return

        fraction = progress / decay_end

        self.epsilon = (
            1.0 - fraction * (1.0 - self.min_epsilon)
        )

    def reset_table(self):
        self.q_table.clear()

    def save(self, filepath="q_table.json"):
        import json

        data = {
            f"{ns},{ew},{green}": values
            for (ns, ew, green), values in self.q_table.items()
        }

        with open(filepath, "w") as file:
            json.dump(data, file, indent=2)

    def load(self, filepath="q_table.json"):
        import json

        with open(filepath, "r") as file:
            data = json.load(file)

        self.q_table = {}

        for key, values in data.items():
            state = tuple(map(int, key.split(",")))

            self.q_table[state] = {
                action: float(value)
                for action, value in values.items()
            }