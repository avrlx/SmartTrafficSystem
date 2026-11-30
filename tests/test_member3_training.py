import json
import tempfile
import unittest
from pathlib import Path

from controllers.q_learning import QLearningController
from controllers.smart_rule import SmartRuleAmbulanceOverride
from training.train import run_episode, train


class Member3ControllerTests(unittest.TestCase):
    def test_queue_boundaries_and_deterministic_tie(self):
        agent = QLearningController(epsilon=0, seed=1)
        self.assertEqual([agent.queue_level(value) for value in (1, 2, 4, 5, 8, 9, 13, 14)],
                         [0, 1, 1, 2, 2, 3, 3, 4])
        self.assertEqual(agent.choose_next_axis({"ns_queue": 0, "ew_queue": 0, "current_green": "NS"}, False), "NS")

    def test_unvisited_demo_state_uses_the_smart_rule_fallback(self):
        agent = QLearningController(epsilon=0)
        self.assertEqual(agent.choose_next_axis({"ns_queue": 9, "ew_queue": 1, "current_green": "EW"}, False), "NS")

    def test_queue_guardrail_rejects_a_bad_learned_action(self):
        agent = QLearningController(epsilon=0)
        state = {"ns_queue": 1, "ew_queue": 12, "current_green": "NS"}
        agent.q_table[agent.get_state(state)] = {"NS": 2.0, "EW": 1.0}
        self.assertEqual(agent.choose_next_axis(state, False), "EW")
        self.assertEqual(agent.last_decision_source, "queue guardrail")

    def test_terminal_update_and_seeded_exploration(self):
        state = {"ns_queue": 2, "ew_queue": 3, "current_green": "NS"}
        first, second = QLearningController(seed=7), QLearningController(seed=7)
        self.assertEqual([first.choose_next_axis(state) for _ in range(8)],
                         [second.choose_next_axis(state) for _ in range(8)])
        agent = QLearningController(learning_rate=1, epsilon=0)
        agent.update(state, "NS", -4, terminal=True)
        self.assertEqual(agent.q_table[agent.get_state(state)]["NS"], -4)

    def test_invalid_load_preserves_table(self):
        agent = QLearningController()
        agent.q_table[(0, 0, 0)] = {"NS": 1.0, "EW": 2.0}
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "bad.json"
            path.write_text(json.dumps({"q_table": {}}), encoding="utf-8")
            with self.assertRaises(ValueError):
                agent.load(path)
        self.assertEqual(agent.q_table[(0, 0, 0)]["NS"], 1.0)

    def test_multiple_ambulances_preserve_current_axis(self):
        controller = SmartRuleAmbulanceOverride()
        self.assertEqual(controller.choose_next_axis({"ns_queue": 0, "ew_queue": 0, "current_green": "EW",
                                                      "ambulance_axes": ["NS", "EW"]}), "EW")


class TrainingTests(unittest.TestCase):
    def test_training_updates_the_selected_action_not_the_previous_green_axis(self):
        class RecordingAgent(QLearningController):
            def __init__(self):
                super().__init__(epsilon=0)
                self.actions = []

            def choose_next_axis(self, state, explore=True):
                return "EW"

            def update(self, state, action, reward, next_state=None, terminal=False):
                self.actions.append(action)
                return super().update(state, action, reward, next_state, terminal)

        agent = RecordingAgent()
        run_episode(agent, seed=3, duration_s=10, explore=False)
        self.assertEqual(agent.actions, ["EW"])

    def test_short_training_writes_outputs_and_is_reproducible(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            args = dict(episodes=2, seed=17, duration_s=20, output_path=root / "model.json",
                        history_path=root / "history.csv", snapshot_dir=root / "snapshots", snapshot_episodes=(0, 1))
            first, first_history = train(**args)
            second, second_history = train(**{**args, "output_path": root / "model2.json",
                                               "history_path": root / "history2.csv", "snapshot_dir": root / "snapshots2"})
            self.assertTrue((root / "model.json").exists())
            self.assertTrue((root / "history.csv").exists())
            self.assertTrue((root / "snapshots" / "episode_0.json").exists())
            self.assertEqual(first_history, second_history)
            self.assertEqual(first.q_table, second.q_table)
            self.assertLessEqual(first_history[-1]["epsilon"], 1.0)

    def test_training_summary_verifies_the_saved_model(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            train(episodes=1, seed=3, duration_s=10, output_path=root / "model.json",
                  history_path=root / "history.csv", snapshot_dir=None, summary_path=root / "summary.json")
            summary = json.loads((root / "summary.json").read_text(encoding="utf-8"))
        self.assertEqual(summary["status"], "complete")
        self.assertTrue(summary["model_loaded"])
        self.assertTrue(summary["deterministic_inference"])
        self.assertTrue(summary["exploration_disabled_for_verification"])


if __name__ == "__main__":
    unittest.main()
