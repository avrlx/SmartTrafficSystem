
import argparse

from simulation.traffic import TrafficSimulation


def main():
    parser = argparse.ArgumentParser(
        description="Smart Traffic Signal Simulation"
    )

    parser.add_argument(
        "--duration",
        type=int,
        default=600,
        help="Simulation duration in seconds"
    )

    parser.add_argument(
        "--seed",
        type=int,
        default=42,
        help="Random seed for reproducibility"
    )

    args = parser.parse_args()

    simulation = TrafficSimulation(seed=args.seed)

    steps = round(
        args.duration / 0.5
    )

    print("\nSMART TRAFFIC SIGNAL SYSTEM")
    print("=" * 40)
    print("Starting simulation...\n")

    for _ in range(steps):
        simulation.step()

    metrics = simulation.get_metrics()

    print("\nSIMULATION RESULTS")
    print("=" * 40)

    for key, value in metrics.items():
        print(f"{key}: {value}")

    print("\nSimulation completed successfully.")


if __name__ == "__main__":
    main()
