
# ==========================================
# SELF-LEARNING TRAFFIC SIGNAL SYSTEM
# Project Configuration
# ==========================================

# Simulation settings
TIME_STEP = 0.5
EPISODE_LENGTH = 20 * 60

# Road settings
ROAD_LENGTH = 150
CAR_LENGTH = 4.5
MIN_GAP = 2

# Vehicle settings
MAX_SPEED = 10
ACCELERATION = 2
BRAKING = 4

# Traffic signal settings
GREEN_DURATION = 10
YELLOW_DURATION = 3
ALL_RED_DURATION = 1
CLEARANCE_DURATION = YELLOW_DURATION + ALL_RED_DURATION

# Safety
MAX_WAIT_TIME = 90

# Q-learning settings
LEARNING_RATE = 0.1
DISCOUNT_FACTOR = 0.9
INITIAL_EPSILON = 1.0
MIN_EPSILON = 0.05

# Ambulance priority
AMBULANCE_REWARD_WEIGHT = 15

# Queue levels for Q-learning
QUEUE_LEVELS = [1, 4, 8, 13]

# Roads
ROADS = ["North", "South", "East", "West"]

# Axes
AXES = ["NS", "EW"]

# Reproducibility
RANDOM_SEED = 42

# Pedestrian simulation
PEDESTRIAN_CROSSINGS = ["North", "South", "East", "West"]

# Average pedestrian arrivals at each crossing
PEDESTRIAN_ARRIVAL_RATE_PER_MIN = 6

# Safety timings
PEDESTRIAN_WALK_DURATION = 12
MAX_PEDESTRIAN_WAIT = 60

# Approximate pedestrian movement parameters
PEDESTRIAN_SPEED = 1.2
CROSSING_WIDTH = 10

# Vehicle generation
VEHICLE_ARRIVAL_RATE_PER_MIN = 10

# Emergency arrivals are scheduled independently of ordinary traffic.  Change
# this one value for demonstrations; ``manual`` leaves only the UI button.
AMBULANCE_FREQUENCY = "normal"  # low, normal, high, manual
AMBULANCE_INTERVALS_S = {"low": 360.0, "normal": 180.0, "high": 90.0, "manual": None}
AMBULANCE_ARRIVAL_START_S = 45.0
AMBULANCE_ARRIVAL_INTERVAL_S = AMBULANCE_INTERVALS_S[AMBULANCE_FREQUENCY]

# Backwards-compatible opt-in for callers that deliberately attach an
# ambulance flag to an ordinary vehicle arrival.  New scenarios use the
# deterministic schedule above instead.
AMBULANCE_PROBABILITY = 0.0

# Version 2 never cuts a green block short; ambulance priority selects the
# next axis and still receives the mandatory yellow/all-red clearance.
MIN_GREEN_BEFORE_PREEMPT = GREEN_DURATION

DT = 0.5
ROAD_LENGTH = 150.0
VEHICLE_LENGTH = 4.5
MIN_GAP = 2.0
MAX_SPEED = 10.0
ACCELERATION = 2.0
BRAKING = 4.0
GREEN_BLOCK = 10.0
YELLOW_DURATION = 3.0
ALL_RED_DURATION = 1.0
MAX_WAIT = 90.0
ROADS = ("North", "South", "East", "West")
AXIS_ROADS = {"NS": ("North", "South"), "EW": ("East", "West")}
