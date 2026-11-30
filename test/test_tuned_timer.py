import unittest

from controllers.tuned_timer import TunedTimerController


class TunedTimerTests(unittest.TestCase):

    def test_default_split(self):
        controller = TunedTimerController()

        expected = [
            "NS", "NS", "NS",
            "EW", "EW", "EW",
        ]

        actual = [
            controller.choose_next_axis()
            for _ in range(6)
        ]

        self.assertEqual(actual, expected)

    def test_custom_split(self):
        controller = TunedTimerController(
            ns_blocks=2,
            ew_blocks=4
        )

        expected = [
            "NS", "NS",
            "EW", "EW", "EW", "EW",
            "NS", "NS",
        ]

        actual = [
            controller.choose_next_axis()
            for _ in range(8)
        ]

        self.assertEqual(actual, expected)

    def test_reset(self):
        controller = TunedTimerController(
            ns_blocks=2,
            ew_blocks=3
        )

        for _ in range(4):
            controller.choose_next_axis()

        controller.reset()

        self.assertEqual(controller.choose_next_axis(), "NS")

    def test_invalid_blocks(self):
        with self.assertRaises(ValueError):
            TunedTimerController(ns_blocks=0, ew_blocks=3)

        with self.assertRaises(ValueError):
            TunedTimerController(ns_blocks=3, ew_blocks=-1)


if __name__ == "__main__":
    unittest.main()