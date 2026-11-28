
from simulation.road import Road

# Create a North road
north = Road("North")

# Add three cars
north.add_vehicle("car", 0)
north.add_vehicle("car", 1)
north.add_vehicle("car", 2)

print("Road:", north.name)
print("Vehicles on road:", len(north.vehicles))
print("Entry backlog:", len(north.backlog))
print("Total queue:", north.queue_count())

# Add an ambulance
north.add_vehicle("ambulance", 3)

print("Ambulance detected:", north.ambulance_present())

# Display vehicles
for vehicle in north.vehicles:
    print(
        vehicle.vehicle_id,
        vehicle.kind,
        vehicle.position,
        vehicle.speed
    )
