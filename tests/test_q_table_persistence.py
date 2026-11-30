import os
import tempfile
import unittest

from controllers.q_learning import QLearningController


class QTablePersistenceTests(unittest.TestCase):

    def test_save_and_load_q_table(self):
        agent = QLearningController()

        state = {
            "ns_queue": 5,
            "ew_queue": 3,
            "current_green": "NS",
        }

        encoded_state = agent.get_state(state)
        agent.q_table[encoded_state] = {
            "NS": 12.5,
            "EW": -3.0,
        }

        with tempfile.NamedTemporaryFile(delete=False) as temp:
            filepath = temp.name

        try:
            agent.save(filepath)

            new_agent = QLearningController()
            new_agent.load(filepath)

            self.assertEqual(
                new_agent.q_table[encoded_state]["NS"],
                12.5,
            )

            self.assertEqual(
                new_agent.q_table[encoded_state]["EW"],
                -3.0,
            )
            self.assertEqual(new_agent.choose_next_axis(state, explore=False), "NS")

        finally:
            if os.path.exists(filepath):
                os.remove(filepath)


if __name__ == "__main__":
    unittest.main()
