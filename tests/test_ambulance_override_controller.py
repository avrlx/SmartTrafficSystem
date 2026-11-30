import unittest

from controllers.smart_rule import SmartRuleAmbulanceOverride


class AmbulanceOverrideTests(unittest.TestCase):

    def setUp(self):
        self.controller = SmartRuleAmbulanceOverride(margin=2)

    def test_ambulance_on_ns(self):
        state = {
            "ns_queue": 2,
            "ew_queue": 15,
            "current_green": "EW",
            "ambulance_axis": "NS"
        }

        self.assertEqual(
            self.controller.choose_next_axis(state), "NS"
        )

    def test_ambulance_on_ew(self):
        state = {
            "ns_queue": 15,
            "ew_queue": 2,
            "current_green": "NS",
            "ambulance_axis": "EW"
        }

        self.assertEqual(
            self.controller.choose_next_axis(state), "EW"
        )

    def test_normal_smart_rule_without_ambulance(self):
        state = {
            "ns_queue": 2,
            "ew_queue": 8,
            "current_green": "NS",
            "ambulance_axis": None
        }

        self.assertEqual(
            self.controller.choose_next_axis(state), "EW"
        )

    def test_keep_current_axis_without_ambulance(self):
        state = {
            "ns_queue": 8,
            "ew_queue": 5,
            "current_green": "NS",
            "ambulance_axis": None
        }

        self.assertEqual(
            self.controller.choose_next_axis(state), "NS"
        )


if __name__ == "__main__":
    unittest.main()