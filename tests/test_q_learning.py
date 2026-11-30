import unittest

from controllers.q_learning import QLearningController


class QLearningTests(unittest.TestCase):

    def setUp(self):
        self.agent = QLearningController(epsilon=0)

    def test_queue_levels(self):
        self.assertEqual(self.agent.queue_level(0), 0)
        self.assertEqual(self.agent.queue_level(1), 0)
        self.assertEqual(self.agent.queue_level(3), 1)
        self.assertEqual(self.agent.queue_level(7), 2)
        self.assertEqual(self.agent.queue_level(10), 3)
        self.assertEqual(self.agent.queue_level(20), 4)

    def test_state_encoding(self):
        state = {
            "ns_queue": 3,
            "ew_queue": 10,
            "current_green": "NS"
        }

        self.assertEqual(self.agent.get_state(state), (1, 3, 0))

    def test_q_table_initialization(self):
        state = {
            "ns_queue": 2,
            "ew_queue": 3,
            "current_green": "NS"
        }

        self.agent.choose_next_axis(state, explore=True)

        encoded = self.agent.get_state(state)

        self.assertIn(encoded, self.agent.q_table)
        self.assertEqual(
            self.agent.q_table[encoded]["NS"], 0.0
        )
        self.assertEqual(
            self.agent.q_table[encoded]["EW"], 0.0
        )

    def test_greedy_evaluation_does_not_mutate_the_q_table(self):
        state = {"ns_queue": 2, "ew_queue": 3, "current_green": "NS"}
        self.agent.choose_next_axis(state, explore=False)
        self.assertEqual(self.agent.q_table, {})

    def test_q_update(self):
        state = {
            "ns_queue": 2,
            "ew_queue": 3,
            "current_green": "NS"
        }

        next_state = {
            "ns_queue": 5,
            "ew_queue": 1,
            "current_green": "EW"
        }

        self.agent.update(
            state=state,
            action="NS",
            reward=-10,
            next_state=next_state
        )

        encoded = self.agent.get_state(state)

        self.assertAlmostEqual(
            self.agent.q_table[encoded]["NS"], -1.0
        )

    def test_epsilon_decay(self):
        self.agent.decay_epsilon(0)

        self.assertAlmostEqual(self.agent.epsilon, 1.0)

        self.agent.decay_epsilon(0.70)

        self.assertAlmostEqual(self.agent.epsilon, 0.05)

    def test_invalid_action(self):
        state = {
            "ns_queue": 2,
            "ew_queue": 3,
            "current_green": "NS"
        }

        with self.assertRaises(ValueError):
            self.agent.update(state, "INVALID", -1, state)

    def test_invalid_green(self):
        state = {
            "ns_queue": 2,
            "ew_queue": 3,
            "current_green": "INVALID"
        }

        with self.assertRaises(ValueError):
            self.agent.get_state(state)


if __name__ == "__main__":
    unittest.main()
