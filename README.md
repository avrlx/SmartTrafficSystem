<h1 align="center">Smart Traffic Control Center</h1>

<p align="center">
  An offline-first traffic simulation that puts fixed-timer control head-to-head with adaptive Q-learning.
  <br />
  Explore live junctions, ambulance priority, and reproducible controller results — all on your own machine.
</p>

<p align="center">
  <a href="https://drive.google.com/file/d/1akP0vBNw17oqIWnpwjckM78nzrDPL_jM/view?usp=drive_link"><strong>▶ Watch the project demo</strong></a>
  &nbsp;·&nbsp;
  <a href="#installation">Get started</a>
  &nbsp;·&nbsp;
  <a href="#reproducible-evaluation">Explore the evaluation</a>
</p>

<p align="center">
  <img alt="Python 3.10+" src="https://img.shields.io/badge/Python-3.10%2B-3776AB?logo=python&logoColor=white" />
  <img alt="Offline simulation" src="https://img.shields.io/badge/Runs-Offline-188038" />
  <img alt="MIT License" src="https://img.shields.io/badge/License-MIT-blue" />
</p>

<p align="center">
  <img src="assets/screenshots/live-comparison-east-west.png" alt="Live side-by-side comparison of fixed-timer and Q-learning traffic controllers" width="100%" />
</p>

<details>
  <summary><strong>See the learning curve, evaluation dashboard, and another live simulation state</strong></summary>
  <br />
  <p align="center">
    <img src="assets/screenshots/learning-curve.png" alt="Q-learning training reward, average waiting time, and exploration curves" width="49%" />
    <img src="assets/screenshots/evaluation-results.png" alt="Controller evaluation charts and scenario metrics" width="49%" />
  </p>
  <p align="center">
    <img src="assets/screenshots/live-comparison-north-south.png" alt="Live comparison showing traffic moving through the north-south phase" width="80%" />
  </p>
</details>

---

## What this project does

Simulates a four-way junction and compares traffic-signal strategies under
identical, seeded traffic schedules. Watch two controllers manage queues and
emergency vehicles in the dashboard, inspect how the Q-learning policy trains,
then run repeatable evaluations and review the saved metrics.

> **Prototype, not infrastructure:** this is an educational simulation. It is
> not calibrated or certified for real-world traffic control.

## Features

- Single four-way junction serving North-South (NS) and East-West (EW) axes.
- One-lane approaches with straight-through vehicle movement.
- Fixed-timer, tuned-timer, smart-rule, smart-rule with ambulance override, and tabular Q-learning control.
- Immutable safety clearance; ambulance preemption for adaptive controllers only.
- Queue accounting that includes stopped vehicles and entry backlog.
- Deterministic, reproducible simulation and evaluation.
- Optional pedestrian simulation, kept outside the core V2 evaluation.
- CSV metrics and visualization for controller comparison.

## Technology Stack

- Python 3.10+
- Tkinter for graphical visualization
- Custom Python simulation engine
- Standard-library tabular Q-learning
- No third-party runtime dependencies

## System Architecture

```text
Simulation → sensor state → controller → safe signal state machine → simulation
```

`TrafficSimulation.get_state()` is the shared sensor interface. Controllers
return only `NS` or `EW`; `TrafficSignal` enforces yellow/all-red clearance,
ambulance priority for adaptive controllers, and the 90-second maximum-wait safety rule. The Tkinter
views render this state and never move vehicles or bypass signal safety.

Team responsibilities:

- Member 1: integration, release documentation, and verification.
- Member 2: vehicle, road, signal, and traffic simulation.
- Member 3: conventional controllers and tabular Q-learning.
- Member 4: schedules, shared metrics, evaluation, and visualization.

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
├── tests/            # Unit and integration tests
├── assets/
│   └── screenshots/  # Dashboard and evaluation screenshots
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

For a short deterministic headless smoke run:

```bash
python3 main.py --duration 5 --seed 42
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

Results append to `results/tuning_v2_1.csv`; duplicate controller/configuration,
scenario, seed, and duration records are not written twice. Training seeds
(`1000–1099`), tuning seeds (`2000–2019`), and locked test seeds
(`3000–3049`) are disjoint. There is deliberately no command that runs the
locked set.

## Training and Model Loading

Train without network access, using only the project's tabular implementation:

```bash
python3 -m training.train --episodes 500 --seed 1000 \
  --output training/q_table.json --history training/training_history.csv
```

The dashboard automatically loads `training/q_table.json` when it exists. If
the file is absent or invalid, it says so and uses a deterministic, explicitly
untrained fallback; it never claims that fallback is trained. Training seeds
are separate from both tuning and locked test seeds.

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

## Reproducing and Interpreting Results

Use the same scenario name, seed, duration, controller configuration, and
simulation revision to
reproduce an evaluation exactly. Evaluation records include all of these
values, plus average/worst/95th-percentile wait, throughput, unfinished
vehicles, queue length, switch rate, and ambulance delay. See
[`results/README.md`](results/README.md) for the verified-result policy and
known limitations.

The official 50-seed locked evaluation is intentionally not exposed as an
ordinary command and has not been run. It is reserved until the design is
frozen.

## Troubleshooting

- Run commands from the repository root with Python 3.10 or newer.
- If `tkinter` is unavailable, install the Tk package supplied by your Python
  distribution, then rerun the dashboard command.
- If the dashboard reports a missing Q-table, run the training command above
  or proceed with its clearly labelled untrained fallback.
- If a result chart is empty, run a tuning evaluation first; charts read
  `results/tuning_v2_1.csv` and never use
  placeholder data.
- If an existing result is not appended, it is a duplicate of the same
  controller/configuration, scenario, seed, and duration.

## Project Status

The repository contains the simulation engine, signal safety logic, conventional and learning controllers, an optional pedestrian extension, and evaluation entry points. Pedestrian behavior is not part of the core V2 benchmark.

Headless training and reproducible controller comparison should use the 20 tuning seeds and 50 locked testing seeds specified for V2 evaluation. Final implementation and locked-test reporting remain separate from development tuning.

## Known Limitations

- One four-way junction, one incoming lane per road, and straight-only travel.
- No lane changing, real sensors, network control, or real-road validation.
- Vehicle arrivals and ambulance events are simulated.
- A trained Q-table is generated locally and is not bundled as a claimed
  benchmark model; compare controllers only using saved evaluation output.
- The 30-minute GUI stability run and locked evaluation remain pending. To run
  the stability check, start the dashboard with
  `python3 -m visualization.dashboard --scenario normal --seed 42`, leave it
  at ×1 for 30 wall-clock minutes, exercise Pause, Step, Reset, Ambulance, and
  scenario selection, then close the window normally and retain the console
  record.

For a concise demonstration script, judge answers, and a 60-second pitch, see
[`PRESENTATION.md`](PRESENTATION.md).

## Team Contribution

Contributions are welcome. Work on individual modules through separate Git branches and pull requests.

## Disclaimer

This is an educational simulation prototype. It is not a certified traffic-control system and must not be connected to real-world traffic infrastructure.

## License

MIT License. Copyright (c) 2026 Aviral Singh.
