import unittest

from controllers.fixed_timer import FixedTimerController


class FixedTimerTests(unittest.TestCase):

    def test_fixed_cycle(self):
        controller = FixedTimerController()

        expected = [
            "NS", "NS", "NS",
            "EW", "EW", "EW",
            "NS", "NS", "NS",
            "EW", "EW", "EW",
        ]

        actual = [
            controller.choose_next_axis()
            for _ in range(12)
        ]

        self.assertEqual(actual, expected)

    def test_reset(self):
        controller = FixedTimerController()

        for _ in range(4):
            controller.choose_next_axis()

        controller.reset()

        self.assertEqual(controller.choose_next_axis(), "NS")


if __name__ == "__main__":
    unittest.main()