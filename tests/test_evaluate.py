import csv
from pathlib import Path
import tempfile
import unittest

from controllers.fixed_timer import FixedTimerController
from controllers.q_learning import QLearningController
from controllers.smart_rule import SmartRuleAmbulanceOverride, SmartRuleController
from controllers.tuned_timer import TunedTimerController
from training.evaluate import LOCKED_TEST_SEEDS, TRAINING_SEEDS, TUNING_SEEDS, append_result, controller_version, evaluate, q_learning_controller
from training.scenarios import get_scenario
from simulation.traffic import TrafficSimulation


class EvaluationTests(unittest.TestCase):
    def test_seed_groups_are_disjoint_and_sized(self):
        self.assertEqual(len(TUNING_SEEDS), 20)
        self.assertEqual(len(LOCKED_TEST_SEEDS), 50)
        self.assertFalse(set(TRAINING_SEEDS) & set(TUNING_SEEDS))
        self.assertFalse(set(TRAINING_SEEDS) & set(LOCKED_TEST_SEEDS))
        self.assertFalse(set(TUNING_SEEDS) & set(LOCKED_TEST_SEEDS))

    def test_schedule_fairness_repeatability_and_all_controllers(self):
        scenario = get_scenario("surge", duration_s=60, ambulance_probability=.1)
        first = evaluate(FixedTimerController(), scenario, 9)
        again = evaluate(FixedTimerController(), scenario, 9)
        self.assertEqual(first.schedule, again.schedule)
        self.assertEqual(first.metrics, again.metrics)
        for controller in (TunedTimerController(), SmartRuleController(), SmartRuleAmbulanceOverride(), QLearningController(epsilon=0)):
            result = evaluate(controller, scenario, 9)
            self.assertEqual(result.schedule, first.schedule)
            self.assertEqual(result.metrics.vehicles_arrived, len(first.schedule))

    def test_csv_is_valid_and_does_not_duplicate(self):
        result = evaluate(FixedTimerController(), get_scenario("low", duration_s=30), 8)
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "results.csv"
            self.assertTrue(append_result(result, path))
            self.assertFalse(append_result(result, path))
            with path.open(newline="", encoding="utf-8") as file:
                rows = list(csv.DictReader(file))
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["scenario"], "Low balanced")

    def test_q_table_is_part_of_controller_version(self):
        first, second = QLearningController(epsilon=0), QLearningController(epsilon=0)
        second.q_table[(0, 0, 0)] = {"NS": 1.0, "EW": 0.0}
        self.assertNotEqual(controller_version(first), controller_version(second))

    def test_evaluation_q_factory_loads_local_model(self):
        source = QLearningController(epsilon=0)
        source.q_table[(0, 0, 0)] = {"NS": 1.0, "EW": 0.0}
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "q_table.json"
            source.save(path)
            self.assertEqual(q_learning_controller(path).q_table, source.q_table)

    def test_schedule_is_fed_identically_to_simulations(self):
        schedule = get_scenario("normal", duration_s=20, ambulance_probability=.2).generate_schedule(12)
        first, second = TrafficSimulation(arrival_schedule=schedule), TrafficSimulation(arrival_schedule=schedule)
        observed_first, observed_second = [], []
        for _ in range(40):
            first.step(); second.step()
            observed_first.extend((v.arrival_time, v.road, v.is_ambulance) for v in first.last_arrivals)
            observed_second.extend((v.arrival_time, v.road, v.is_ambulance) for v in second.last_arrivals)
        self.assertEqual(observed_first, observed_second)
        self.assertEqual(len(observed_first), len(schedule))


if __name__ == "__main__":
    unittest.main()
