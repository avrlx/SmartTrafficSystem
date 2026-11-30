import unittest

from controllers.smart_rule import SmartRuleController


class SmartRuleTests(unittest.TestCase):

    def setUp(self):
        self.controller = SmartRuleController(margin=2)

    def test_switch_to_ew_when_ew_queue_is_much_larger(self):
        state = {
            "ns_queue": 3,
            "ew_queue": 8,
            "current_green": "NS"
        }

        self.assertEqual(
            self.controller.choose_next_axis(state), "EW"
        )

    def test_keep_ns_when_difference_is_within_margin(self):
        state = {
            "ns_queue": 5,
            "ew_queue": 7,
            "current_green": "NS"
        }

        self.assertEqual(
            self.controller.choose_next_axis(state), "NS"
        )

    def test_switch_to_ns_when_ns_queue_is_much_larger(self):
        state = {
            "ns_queue": 10,
            "ew_queue": 3,
            "current_green": "EW"
        }

        self.assertEqual(
            self.controller.choose_next_axis(state), "NS"
        )

    def test_keep_ew_when_difference_is_within_margin(self):
        state = {
            "ns_queue": 7,
            "ew_queue": 5,
            "current_green": "EW"
        }

        self.assertEqual(
            self.controller.choose_next_axis(state), "EW"
        )

    def test_invalid_current_green(self):
        state = {
            "ns_queue": 5,
            "ew_queue": 5,
            "current_green": "INVALID"
        }

        with self.assertRaises(ValueError):
            self.controller.choose_next_axis(state)


if __name__ == "__main__":
    unittest.main()