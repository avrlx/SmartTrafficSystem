
from simulation.signal import SignalController
from simulation.pedestrian import PedestrianSystem

signal = SignalController()
pedestrians = PedestrianSystem()

dt = 0.5
current_time = 0.0

print("Initial phase:", signal.phase)

# Ambulance is approaching from East/West.
# It should not interrupt the current green immediately.
for _ in range(4):
    current_time += dt
    signal.step(
        dt, current_time, pedestrians,
        ambulance_axis="EW"
    )

print("After minimum green:", signal.phase)

assert signal.phase == "YELLOW"

# Complete yellow and all-red clearance.
for _ in range(8):
    current_time += dt
    signal.step(
        dt, current_time, pedestrians,
        ambulance_axis="EW"
    )

print("After clearance:", signal.phase)

assert signal.phase == "EW_GREEN"

# Ambulance remains on the EW approach.
for _ in range(8):
    current_time += dt
    signal.step(
        dt, current_time, pedestrians,
        ambulance_axis="EW"
    )

assert signal.phase == "EW_GREEN"

# Ambulance has now passed.
for _ in range(2):
    current_time += dt
    signal.step(
        dt, current_time, pedestrians,
        ambulance_axis=None
    )

print("After ambulance clears:", signal.phase)

assert signal.phase == "YELLOW"

print("Ambulance priority test passed.")
