import unittest

from config import ALL_RED_DURATION, GREEN_DURATION, TIME_STEP, YELLOW_DURATION
from simulation.signal import Phase, TrafficSignal


def advance(signal, seconds, **kwargs):
    for _ in range(round(seconds / TIME_STEP)):
        signal.update(TIME_STEP, **kwargs)


class SignalTests(unittest.TestCase):
    def test_initial_axis_and_invalid_axes(self):
        self.assertEqual(TrafficSignal("NS").phase, Phase.NS_GREEN)
        self.assertEqual(TrafficSignal("EW").phase, Phase.EW_GREEN)
        with self.assertRaises(ValueError):
            TrafficSignal("bad")
        with self.assertRaises(ValueError):
            TrafficSignal().request_axis("bad")
        with self.assertRaises(ValueError):
            TrafficSignal().update(0)

    def test_normal_green_last_exactly_one_block(self):
        signal = TrafficSignal("NS")
        advance(signal, GREEN_DURATION - TIME_STEP, requested_axis="EW")
        self.assertEqual(signal.phase, Phase.NS_GREEN)
        signal.update(TIME_STEP, requested_axis="EW")
        self.assertEqual(signal.phase, Phase.YELLOW)
        self.assertFalse(signal.is_green("NS"))
        self.assertFalse(signal.is_green("EW"))

    def test_default_schedule_alternates_blocks(self):
        signal = TrafficSignal("NS")
        advance(signal, GREEN_DURATION)
        self.assertEqual(signal.phase, Phase.YELLOW)
        advance(signal, YELLOW_DURATION + ALL_RED_DURATION)
        self.assertEqual(signal.phase, Phase.EW_GREEN)

    def test_countdown_is_derived_from_the_authoritative_phase_clock(self):
        signal = TrafficSignal()
        self.assertEqual(signal.countdown_seconds, GREEN_DURATION)
        signal.update(TIME_STEP)
        self.assertEqual(signal.remaining_time, GREEN_DURATION - TIME_STEP)
        self.assertEqual(signal.countdown_seconds, GREEN_DURATION)
        advance(signal, GREEN_DURATION - TIME_STEP)
        self.assertEqual(signal.phase, Phase.YELLOW)
        self.assertEqual(signal.countdown_seconds, YELLOW_DURATION)

    def test_clearance_durations_and_no_opposing_green(self):
        signal = TrafficSignal("NS")
        advance(signal, GREEN_DURATION, requested_axis="EW")
        advance(signal, YELLOW_DURATION - TIME_STEP)
        self.assertEqual(signal.phase, Phase.YELLOW)
        signal.update(TIME_STEP)
        self.assertEqual(signal.phase, Phase.ALL_RED)
        advance(signal, ALL_RED_DURATION - TIME_STEP)
        self.assertEqual(signal.phase, Phase.ALL_RED)
        signal.update(TIME_STEP)
        self.assertEqual(signal.phase, Phase.EW_GREEN)
        self.assertTrue(signal.is_green("EW"))
        self.assertFalse(signal.is_green("NS"))

    def test_request_change_during_clearance_does_not_bypass_it(self):
        signal = TrafficSignal("NS")
        advance(signal, GREEN_DURATION, requested_axis="EW")
        advance(signal, YELLOW_DURATION / 2, requested_axis="NS")
        self.assertEqual(signal.phase, Phase.YELLOW)
        advance(signal, YELLOW_DURATION / 2)
        self.assertEqual(signal.phase, Phase.ALL_RED)
        advance(signal, ALL_RED_DURATION)
        self.assertEqual(signal.phase, Phase.EW_GREEN)

    def test_wait_cap_is_only_applied_at_green_boundary(self):
        signal = TrafficSignal("NS")
        advance(signal, GREEN_DURATION - TIME_STEP, max_wait_axis="EW")
        self.assertEqual(signal.phase, Phase.NS_GREEN)
        signal.update(TIME_STEP, max_wait_axis="EW")
        self.assertEqual(signal.phase, Phase.YELLOW)

    def test_repeated_requests_cannot_create_direct_green_transition(self):
        signal = TrafficSignal("NS")
        for _ in range(round(GREEN_DURATION / TIME_STEP)):
            signal.update(TIME_STEP, requested_axis="EW")
        for _ in range(20):
            self.assertNotEqual((signal.is_green("NS"), signal.is_green("EW")), (True, True))
            signal.update(TIME_STEP, requested_axis="NS")


if __name__ == "__main__":
    unittest.main()
