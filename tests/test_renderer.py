import unittest

from config import CAR_LENGTH, MIN_GAP, ROADS
from simulation.road import Vehicle
from simulation.traffic import TrafficSimulation
from visualization.renderer import JunctionRenderer


class _Canvas:
    def __init__(self, width=800, height=600):
        self.width, self.height, self.items = width, height, []

    def winfo_width(self): return self.width
    def winfo_height(self): return self.height
    def delete(self, *_): self.items.clear()

    def _add(self, kind, *args, **kwargs):
        self.items.append((kind, args, kwargs))

    def create_rectangle(self, *args, **kwargs): self._add("rectangle", *args, **kwargs)
    def create_text(self, *args, **kwargs): self._add("text", *args, **kwargs)
    def create_line(self, *args, **kwargs): self._add("line", *args, **kwargs)
    def create_oval(self, *args, **kwargs): self._add("oval", *args, **kwargs)
    def create_polygon(self, *args, **kwargs): self._add("polygon", *args, **kwargs)


class RendererTests(unittest.TestCase):
    def test_vehicle_silhouette_is_enlarged(self):
        canvas = _Canvas()
        JunctionRenderer(canvas)._vehicle(Vehicle(1, "North"), 100, 100, (0, 1), 10, 0)
        body = canvas.items[0][1]
        self.assertGreater(max(body[1::2]) - min(body[1::2]), CAR_LENGTH * 10)

    def test_drawing_does_not_change_the_simulation(self):
        simulation = TrafficSimulation(arrival_probabilities={road: 0.0 for road in ROADS})
        simulation.spawn("North", ambulance=True)
        before = simulation.get_state()
        JunctionRenderer(_Canvas()).draw(simulation)
        self.assertEqual(simulation.get_state(), before)

    def test_vehicle_position_and_ambulance_are_drawn_from_simulation(self):
        simulation = TrafficSimulation(arrival_probabilities={road: 0.0 for road in ROADS})
        car = simulation.spawn("North", ambulance=True)
        car.position = -75.0
        canvas = _Canvas()
        JunctionRenderer(canvas).draw(simulation)
        ambulance = next(item for item in canvas.items if item[0] == "polygon" and item[2].get("fill") == "#f8fafc")
        self.assertLess(max(ambulance[1][1::2]), 160)  # North vehicle is upstream of its stop line.
        self.assertTrue(any(item[0] == "line" and item[2].get("fill") == "#ef4444" for item in canvas.items))

    def test_queued_vehicle_silhouettes_do_not_overlap(self):
        simulation = TrafficSimulation(arrival_probabilities={road: 0.0 for road in ROADS}, ambulance_interval_s=None)
        leader = simulation.spawn("North")
        leader.position = -10
        follower = simulation.spawn("North")
        follower.position = leader.position - CAR_LENGTH - MIN_GAP
        canvas = _Canvas()
        JunctionRenderer(canvas).draw(simulation)
        bodies = {item[2]["fill"]: item[1] for item in canvas.items
                  if item[0] == "polygon" and item[2].get("fill") in JunctionRenderer._CAR_COLOURS}
        leader_y = bodies[JunctionRenderer._CAR_COLOURS[leader.vehicle_id % len(JunctionRenderer._CAR_COLOURS)]][1::2]
        follower_y = bodies[JunctionRenderer._CAR_COLOURS[follower.vehicle_id % len(JunctionRenderer._CAR_COLOURS)]][1::2]
        self.assertLessEqual(max(follower_y), min(leader_y))

    def test_signal_lights_and_resize_render(self):
        simulation = TrafficSimulation(arrival_probabilities={road: 0.0 for road in ROADS})
        for canvas in (_Canvas(420, 420), _Canvas(1100, 700)):
            JunctionRenderer(canvas).draw(simulation)
            self.assertTrue(any(item[0] == "oval" and item[2].get("fill") == "#34d399" for item in canvas.items))
            self.assertTrue(any(item[0] == "text" and "NS GREEN" in item[2].get("text", "") for item in canvas.items))

    def test_crossed_vehicle_is_drawn_through_the_junction(self):
        simulation = TrafficSimulation(arrival_probabilities={road: 0.0 for road in ROADS})
        vehicle = simulation.spawn("North")
        vehicle.position, vehicle.speed = -1, 10
        simulation.step()
        simulation.step()
        canvas = _Canvas()
        JunctionRenderer(canvas).draw(simulation)
        self.assertTrue(simulation.transit_vehicles)
        self.assertGreaterEqual(sum(item[0] == "polygon" for item in canvas.items), 2)

    def test_transit_paths_remain_straight_and_in_separate_lanes(self):
        positions = {}
        for index, road in enumerate(ROADS, 1):
            vehicle = Vehicle(index, road)
            vehicle.position = 20
            positions[road] = JunctionRenderer._transit_position(vehicle, 400, 300, 90, 800, 600, 1)
        self.assertEqual(positions["North"][2], (0.0, 1.0))
        self.assertEqual(positions["South"][2], (0.0, -1.0))
        self.assertEqual(positions["East"][2], (-1.0, 0.0))
        self.assertEqual(positions["West"][2], (1.0, 0.0))
        self.assertLess(positions["North"][0], 400)
        self.assertGreater(positions["South"][0], 400)
        self.assertGreater(positions["East"][1], 300)
        self.assertLess(positions["West"][1], 300)


if __name__ == "__main__":
    unittest.main()
