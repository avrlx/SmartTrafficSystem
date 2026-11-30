# Smart Traffic Light System

An offline Python simulation of a four-way traffic junction with adaptive signal control, ambulance prioritization, and reinforcement learning.

## Features

- Single four-way junction serving North-South (NS) and East-West (EW) axes.
- One-lane approaches with straight-through vehicle movement.
- Fixed-timer, tuned-timer, smart-rule, smart-rule with ambulance override, and tabular Q-learning control.
- Immutable safety clearance and ambulance preemption hierarchy.
- Queue accounting that includes stopped vehicles and entry backlog.
- Deterministic, reproducible simulation and evaluation.
- Optional pedestrian simulation, kept outside the core V2 evaluation.
- CSV metrics and visualization for controller comparison.

## Technology Stack

- Python 3.10+
- Tkinter for graphical visualization
- Custom Python simulation engine
- Standard-library tabular Q-learning
- Pygame or Tkinter-based visualization
- Matplotlib for optional performance graphs

## Core V2 Parameters

| Parameter | Value |
|---|---:|
| Simulation step | 0.5 seconds |
| Approach road length | 150 metres |
| Vehicle length | 4.5 metres |
| Minimum vehicle gap | 2 metres |
| Maximum vehicle speed | 10 m/s |
| Acceleration | 2 m/s² |
| Braking | 4 m/s² |
| Green block | 10 seconds |
| Yellow phase | 3 seconds |
| All-red phase | 1 second |
| Maximum vehicle wait | 90 seconds |
| Episode duration | 20 minutes (1,200 seconds) |

No controller decision can skip the 4-second yellow/all-red clearance. A continuous vehicle wait exceeding 90 seconds forces the appropriate axis, except that ambulance preemption has priority.

## Project Structure

```text
SmartTrafficSystem/
├── simulation/        # Physics, traffic, signals, optional pedestrian extension
├── controllers/      # Fixed, tuned, smart-rule, and Q-learning controllers
├── training/         # Training, scenarios, evaluation, and metrics
├── visualization/    # Renderer and comparison dashboard
├── test/             # Unit and integration tests
├── results/          # CSV exports and benchmark logs
├── config.py         # Shared V2 constants
├── main.py           # Application entry point
├── requirements.txt
├── README.md
└── LICENSE
```

## Requirements

- Python 3.10 or newer
- Git
- Tkinter (usually included with Python installations)

## Installation

Clone the repository, then enter the project directory:

```bash
cd SmartTrafficSystem
```

Create a virtual environment:

```bash
python3 -m venv .venv
```

Activate it on macOS/Linux:

```bash
source .venv/bin/activate
```

On Windows:

```powershell
.venv\Scripts\activate
```

Install dependencies:

```bash
pip install -r requirements.txt
```

## Run the Project

```bash
python main.py
```

## Run Tests

```bash
python3 -m unittest discover -s tests -v
```

## Reproducible Evaluation

Traffic is generated once from a local seed and fed unchanged to every
controller. The seven scenarios use an ambulance-free saturated fixed-timer
calibration of 27.8 vehicles/minute (556 departures in 1,200 simulated
seconds); rerun this calibration if the simulation physics changes.

```bash
python3 -m training.evaluate --calibrate
```

Run ordinary development/tuning evaluations (20 public tuning seeds only):

```bash
python3 -m training.evaluate --scenario normal --controller all
python3 -m training.evaluate --scenario all --controller fixed
```

Results append to `results/tuning.csv`; duplicate controller/configuration,
scenario, seed, and duration records are not written twice. Training seeds
(`1000–1099`), tuning seeds (`2000–2019`), and locked test seeds
(`3000–3049`) are disjoint. There is deliberately no command that runs the
locked set.

## Visual Debugging and Dashboard

```bash
# One fixed-timer debug viewer
python3 -m visualization.dashboard --viewer --scenario normal --seed 42

# Fair fixed-timer vs. Q-learning comparison
python3 -m visualization.dashboard --scenario normal --seed 42
```

The dashboard uses a fixed 0.5-second simulation step and a shared arrival
schedule. Its Results and Learning curve buttons display saved CSV data only;
they show an empty state until evaluations or training have been run.

## Project Status

The repository contains the simulation engine, signal safety logic, conventional and learning controllers, an optional pedestrian extension, and evaluation entry points. Pedestrian behavior is not part of the core V2 benchmark.

Headless training and reproducible controller comparison should use the 20 tuning seeds and 50 locked testing seeds specified for V2 evaluation. Final implementation and locked-test reporting remain separate from development tuning.

## Team Contribution

Contributions are welcome. Work on individual modules through separate Git branches and pull requests.

## Disclaimer

This is an educational simulation prototype. It is not a certified traffic-control system and must not be connected to real-world traffic infrastructure.

## License

MIT License. Copyright (c) 2026 Aviral Singh.
