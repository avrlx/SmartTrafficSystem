import unittest

from config import ALL_RED_DURATION, MIN_GREEN_BEFORE_PREEMPT, ROADS, TIME_STEP, YELLOW_DURATION
from simulation.signal import Phase
from simulation.traffic import TrafficSimulation


def no_arrivals():
    return {road: 0.0 for road in ROADS}


def advance(simulation, seconds):
    for _ in range(round(seconds / TIME_STEP)):
        simulation.step()


class AmbulanceTests(unittest.TestCase):
    def test_ambulance_does_not_preempt_when_priority_is_disabled(self):
        simulation = TrafficSimulation(seed=0, arrival_probabilities=no_arrivals(), ambulance_priority=False)
        simulation.spawn("East", ambulance=True)
        advance(simulation, MIN_GREEN_BEFORE_PREEMPT - TIME_STEP)
        simulation.step(requested_axis="NS")
        self.assertEqual(simulation.signal.phase, Phase.NS_GREEN)
        self.assertEqual(simulation.get_state()["ambulance_priority_status"], "disabled")

    def test_opposing_ambulance_starts_safe_preemption_after_minimum_green(self):
        simulation = TrafficSimulation(seed=0, arrival_probabilities=no_arrivals())
        simulation.spawn("East", ambulance=True)
        advance(simulation, MIN_GREEN_BEFORE_PREEMPT - TIME_STEP)
        self.assertEqual(simulation.signal.phase, Phase.NS_GREEN)
        simulation.step()
        self.assertEqual(simulation.signal.phase, Phase.YELLOW)
        self.assertFalse(simulation.signal.is_green("NS"))
        self.assertFalse(simulation.signal.is_green("EW"))
        advance(simulation, YELLOW_DURATION)
        self.assertEqual(simulation.signal.phase, Phase.ALL_RED)
        advance(simulation, ALL_RED_DURATION)
        self.assertEqual(simulation.signal.phase, Phase.EW_GREEN)

    def test_ambulance_on_current_green_does_not_switch(self):
        simulation = TrafficSimulation(seed=0, arrival_probabilities=no_arrivals())
        simulation.spawn("North", ambulance=True)
        advance(simulation, 10)
        self.assertEqual(simulation.signal.phase, Phase.NS_GREEN)
        self.assertEqual(simulation.signal.switches, 0)

    def test_ambulance_arriving_during_yellow_keeps_full_clearance(self):
        simulation = TrafficSimulation(seed=0, arrival_probabilities=no_arrivals())
        simulation.spawn("East", ambulance=True)
        advance(simulation, MIN_GREEN_BEFORE_PREEMPT)
        self.assertEqual(simulation.signal.phase, Phase.YELLOW)
        simulation.spawn("North", ambulance=True)
        advance(simulation, YELLOW_DURATION)
        self.assertEqual(simulation.signal.phase, Phase.ALL_RED)
        advance(simulation, ALL_RED_DURATION)
        self.assertEqual(simulation.signal.phase, Phase.NS_GREEN)

    def test_multiple_ambulances_have_deterministic_current_green_tie_break(self):
        simulation = TrafficSimulation(seed=0, arrival_probabilities=no_arrivals())
        simulation.spawn("North", ambulance=True)
        simulation.spawn("East", ambulance=True)
        self.assertEqual(simulation.detected_ambulance_axis(), "NS")
        advance(simulation, MIN_GREEN_BEFORE_PREEMPT + 2)
        self.assertEqual(simulation.signal.phase, Phase.NS_GREEN)

    def test_wait_cap_resumes_after_current_green_ambulance_is_served(self):
        simulation = TrafficSimulation(seed=0, arrival_probabilities=no_arrivals())
        waiting = simulation.spawn("East")
        waiting.wait_time = 90
        simulation.spawn("North", ambulance=True)
        advance(simulation, 20)
        self.assertEqual(simulation.total_ambulances_passed, 1)
        self.assertEqual(simulation.signal.phase, Phase.YELLOW)


if __name__ == "__main__":
    unittest.main()
