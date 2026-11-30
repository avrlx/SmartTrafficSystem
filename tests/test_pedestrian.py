
from simulation.pedestrian import PedestrianSystem

pedestrians = PedestrianSystem()

# Add test pedestrians manually for predictable results
pedestrians.queues["North"].extend([0.0, 5.0])
pedestrians.queues["East"].append(7.0)

print("Waiting before walk:", pedestrians.waiting_count())
print("Oldest wait:", pedestrians.oldest_wait(10.0))

started = pedestrians.start_walk(10.0)

print("Walk phase started:", started)
print("Pedestrians served:", pedestrians.total_served)
print("Waiting after walk:", pedestrians.waiting_count())
print("Walking active:", pedestrians.walking)
print("Average pedestrian wait:", pedestrians.average_wait())

assert started is True
assert pedestrians.total_served == 3
assert pedestrians.waiting_count() == 0
assert pedestrians.walking is True

print("Pedestrian test passed.")
