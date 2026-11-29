import unittest

from training.scenarios import ROADS, generate_schedule, get_scenario


class ScenarioTests(unittest.TestCase):
    def test_same_seed_same_schedule(self):
        a = generate_schedule("normal", seed=123)
        b = generate_schedule("normal", seed=123)
        self.assertEqual(a, b)

    def test_different_seed_changes_schedule(self):
        a = generate_schedule("normal", seed=123)
        b = generate_schedule("normal", seed=124)
        self.assertNotEqual(a, b)

    def test_all_roads_are_valid(self):
        schedule = generate_schedule("heavy", seed=1)
        self.assertTrue(schedule)
        self.assertTrue(all(item.road in ROADS for item in schedule))

    def test_shifting_scenario_changes_rates(self):
        scenario = get_scenario("shifting", duration_s=1200)
        self.assertEqual(scenario._rates_at(0), {"N": 14, "S": 14, "E": 3, "W": 3})
        self.assertEqual(scenario._rates_at(700), {"N": 3, "S": 3, "E": 14, "W": 14})

    def test_unknown_scenario_raises(self):
        with self.assertRaises(ValueError):
            get_scenario("not-a-scenario")


if __name__ == "__main__":
    unittest.main()
