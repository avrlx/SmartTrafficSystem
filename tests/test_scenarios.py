import unittest

from training.scenarios import ROADS, SCENARIO_NAMES, generate_schedule, get_scenario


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
        self.assertGreater(scenario._rates_at(0)["N"], scenario._rates_at(0)["E"])
        self.assertGreater(scenario._rates_at(700)["E"], scenario._rates_at(700)["N"])

    def test_all_required_scenarios_exist_and_surge_is_higher(self):
        self.assertEqual(len(SCENARIO_NAMES), 7)
        surge = get_scenario("surge")
        self.assertGreater(sum(surge._rates_at(surge.surge_start_s).values()), sum(surge.rates_vpm.values()))

    def test_unknown_scenario_raises(self):
        with self.assertRaises(ValueError):
            get_scenario("not-a-scenario")

    def test_automatic_ambulances_are_seeded_schedule_events(self):
        scenario = get_scenario("normal", duration_s=250)
        first, second = scenario.generate_schedule(17), scenario.generate_schedule(17)
        ambulances = [arrival for arrival in first if arrival.is_ambulance]
        self.assertEqual(first, second)
        self.assertTrue(ambulances)
        self.assertEqual(ambulances[0].time_s, 45.0)


if __name__ == "__main__":
    unittest.main()
