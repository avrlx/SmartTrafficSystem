
from simulation.traffic import TrafficSimulation

simulation = TrafficSimulation(seed=42)

print("Starting traffic simulation...")

for _ in range(1200):
    simulation.step()

metrics = simulation.get_metrics()

print("\n--- SIMULATION RESULTS ---")
print("Simulation time:", metrics["time"], "seconds")
print("Signal phase:", metrics["signal_phase"])
print("Vehicle queues:", metrics["vehicle_queues"])
print("Vehicles arrived:", metrics["total_vehicles_arrived"])
print("Vehicles passed:", metrics["total_vehicles_passed"])
print("Ambulances arrived:", metrics["ambulances_arrived"])
print("Ambulances passed:", metrics["ambulances_passed"])
print("Pedestrians waiting:", metrics["pedestrians_waiting"])
print("Pedestrians served:", metrics["pedestrians_served"])
print("Pedestrian average wait:", metrics["pedestrian_average_wait"])

assert metrics["time"] == 600.0
assert metrics["total_vehicles_arrived"] > 0
assert metrics["pedestrians_served"] >= 0

print("\nIntegrated simulation test passed.")
