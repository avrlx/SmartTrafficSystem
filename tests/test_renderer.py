import unittest

from config import ROADS
from simulation.traffic import TrafficSimulation
from visualization.renderer import JunctionRenderer


class _Canvas:
    def winfo_width(self): return 800
    def winfo_height(self): return 600
    def delete(self, *_): pass
    def create_rectangle(self, *_, **__): pass
    def create_text(self, *_, **__): pass


class RendererTests(unittest.TestCase):
    def test_drawing_does_not_change_the_simulation(self):
        simulation = TrafficSimulation(arrival_probabilities={road: 0.0 for road in ROADS})
        simulation.spawn("North", ambulance=True)
        before = simulation.get_state()
        JunctionRenderer(_Canvas()).draw(simulation)
        self.assertEqual(simulation.get_state(), before)


if __name__ == "__main__":
    unittest.main()
