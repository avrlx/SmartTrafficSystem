
from simulation.signal import SignalController
from simulation.pedestrian import PedestrianSystem

signal = SignalController()
pedestrians = PedestrianSystem()

# Exactly one pedestrian, waiting for 100 seconds
pedestrians.queues["North"].append(-100.0)

print("Initial phase:", signal.phase)

dt = 0.5

for step in range(1, 29):
    current_time = step * dt

    # No pedestrians.step() here.
    # We are testing signal logic, not random arrivals.
    signal.step(dt, current_time, pedestrians)

print("Phase after 14 seconds:", signal.phase)
print("Pedestrian walk active:", signal.pedestrian_walk_active())
print("Pedestrians served:", pedestrians.total_served)
print("Vehicles allowed:", signal.vehicle_green_axis())

assert signal.phase == "PED_WALK"
assert pedestrians.total_served == 1
assert pedestrians.waiting_count() == 0
assert signal.vehicle_green_axis() is None

print("Signal controller test passed.")
