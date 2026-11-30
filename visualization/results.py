"""Small, dependency-free charts for real evaluation CSV output."""
from __future__ import annotations

import csv
from pathlib import Path


METRICS = ("average_wait_s", "vehicles_passed_per_hour", "average_ambulance_delay_s")


def load_results(path="results/tuning_v2_1.csv"):
    path = Path(path)
    if not path.exists():
        return []
    with path.open(newline="", encoding="utf-8") as file:
        return list(csv.DictReader(file))


def open_results_window(parent, path="results/tuning_v2_1.csv"):
    """Render saved data only, or an explicit empty state when none exists."""
    import tkinter as tk
    from tkinter import ttk

    window = tk.Toplevel(parent); window.title("Saved evaluation results")
    rows = load_results(path)
    if not rows:
        ttk.Label(window, text=f"No saved evaluations at {path}. Run training.evaluate first.", padding=24).pack()
        return window
    metric = tk.StringVar(value=METRICS[0])
    canvas = tk.Canvas(window, width=760, height=420, background="white"); canvas.pack(fill="both", expand=True)
    ttk.Combobox(window, values=METRICS, textvariable=metric, state="readonly").pack()

    def draw(*_):
        selected, totals, counts = metric.get(), {}, {}
        for row in rows:
            key = f"{row['scenario']}\n{row['controller']}"
            totals[key] = totals.get(key, 0) + float(row.get(selected) or 0)
            counts[key] = counts.get(key, 0) + 1
        values = [(key, totals[key] / counts[key]) for key in sorted(totals)]
        canvas.delete("all")
        canvas.create_text(12, 12, anchor="nw", text=selected, fill="black")
        maximum = max((value for _, value in values), default=1) or 1
        width = max(45, 720 // max(1, len(values)))
        for index, (label, value) in enumerate(values):
            x, height = 25 + index * width, 330 * value / maximum
            canvas.create_rectangle(x, 380-height, x+width-8, 380, fill="#38bdf8", outline="")
            canvas.create_text(x, 395, anchor="nw", text=label, fill="black")
            canvas.create_text(x, 370-height, anchor="sw", text=f"{value:.1f}", fill="black")
    metric.trace_add("write", draw); draw()
    return window


def open_learning_curve(parent, path="training/training_history.csv"):
    """Draw the saved training reward history, without inventing missing data."""
    import tkinter as tk
    from tkinter import ttk

    rows = load_results(path)
    window = tk.Toplevel(parent); window.title("Learning curve")
    if not rows:
        ttk.Label(window, text=f"No training history at {path}.", padding=24).pack()
        return window
    points = [(float(row["episode"]), float(row["reward"])) for row in rows]
    canvas = tk.Canvas(window, width=760, height=420, background="white"); canvas.pack()
    maximum = max(abs(value) for _, value in points) or 1
    previous = None
    for episode, reward in points:
        point = (30 + 700 * episode / points[-1][0], 210 - 180 * reward / maximum)
        if previous: canvas.create_line(*previous, *point, fill="#2563eb")
        previous = point
    canvas.create_text(12, 12, anchor="nw", text="Saved training reward by episode", fill="black")
    return window
