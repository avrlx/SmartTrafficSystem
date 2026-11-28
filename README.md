# Smart Traffic Signal System with Ambulance & Pedestrian Priority

An intelligent four-way traffic intersection simulation that combines adaptive traffic signal management, ambulance prioritization, pedestrian safety, and reinforcement learning.

## Features

- Four-way traffic intersection simulation.
- Vehicle arrival and queue management.
- Fixed-time traffic signal controller.
- Adaptive traffic control using queue information.
- Ambulance detection and emergency signal priority.
- Pedestrian arrival, waiting queues, and crossing phases.
- Q-learning-based traffic optimization (in development).
- Traffic performance comparison and visualization (in development).

## Technology Stack

- Python 3.10+
- Tkinter for graphical visualization
- Custom Python simulation engine
- Q-learning implemented using Python
- Matplotlib for optional performance graphs

## Project Structure

```text
SmartTrafficSystem/
├── simulation/
├── controllers/
├── training/
├── visualization/
├── tests/
├── results/
├── config.py
├── main.py
├── requirements.txt
├── README.md
└── .gitignore
```

## Requirements

- Python 3.10 or newer
- Git
- Tkinter (usually included with Python installations)

## Installation

Clone the repository:

```bash
git clone https://github.com/YOUR_USERNAME/SmartTrafficSystem.git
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
python tests/test_traffic.py
python tests/test_signal.py
python tests/test_ambulance.py
```

## Project Status

The current development stage includes the basic traffic simulation engine, pedestrian queues, signal phases, and initial ambulance-priority logic.

Q-learning integration, graphical visualization, and systematic performance evaluation are planned development stages.

## Team Contribution

Contributions are welcome. Work on individual modules through separate Git branches and pull requests.

## Disclaimer

This is an educational simulation prototype. It is not a certified traffic-control system and must not be connected to real-world traffic infrastructure.

## License

MIT License (add a LICENSE file before distributing the project under this license).
