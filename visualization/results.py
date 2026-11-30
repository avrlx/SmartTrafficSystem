"""Small, dependency-free charts for real evaluation CSV output."""
from __future__ import annotations

import csv
from pathlib import Path


METRICS = ("average_wait_s", "vehicles_passed_per_hour", "average_ambulance_delay_s")
BG, CARD, TEXT, MUTED, ACCENT, SUCCESS = "#08111f", "#101c2d", "#f8fafc", "#94a3b8", "#38bdf8", "#34d399"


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

    window = tk.Toplevel(parent)
    window.title("Smart Traffic Control Center — Evaluation Results")
    window.configure(background=BG)
    window.geometry("1040x700")
    rows = load_results(path)
    if not rows:
        tk.Label(window, text=f"No saved evaluations at {path}. Run training.evaluate first.", bg=BG, fg=TEXT, padx=24, pady=24).pack()
        return window
    metric = tk.StringVar(value=METRICS[0])
    heading = tk.Frame(window, bg=BG, padx=18, pady=16); heading.pack(fill="x")
    tk.Label(heading, text="EVALUATION RESULTS", bg=BG, fg=TEXT, font=("TkDefaultFont", 15, "bold")).pack(side="left")
    ttk.Combobox(heading, values=METRICS, textvariable=metric, state="readonly", width=28).pack(side="right")
    canvas = tk.Canvas(window, height=330, background=CARD, highlightthickness=0); canvas.pack(fill="x", padx=18, pady=(0, 12))
    columns = ("controller", "scenario", "average_wait_s", "vehicles_passed_per_hour", "average_ambulance_delay_s")
    tree = ttk.Treeview(window, columns=columns, show="headings", height=10)
    labels = ("Controller", "Scenario", "Avg wait (s)", "Vehicles/hour", "Ambulance delay (s)")
    for column, label in zip(columns, labels):
        tree.heading(column, text=label)
        tree.column(column, width=190, anchor="center")
    tree.pack(fill="both", expand=True, padx=18, pady=(0, 18))

    def draw(*_):
        selected, totals, counts = metric.get(), {}, {}
        for row in rows:
            key = (row["controller"], row["scenario"])
            totals[key] = totals.get(key, 0) + float(row.get(selected) or 0)
            counts[key] = counts.get(key, 0) + 1
        values = [(key, totals[key] / counts[key]) for key in sorted(totals)]
        canvas.delete("all")
        canvas.create_text(16, 16, anchor="nw", text=f"AVERAGE {selected.replace('_', ' ').upper()} BY CONTROLLER / SCENARIO", fill=TEXT, font=("TkDefaultFont", 9, "bold"))
        maximum = max((value for _, value in values), default=1) or 1
        width = max(28, (canvas.winfo_width() - 40) // max(1, len(values)))
        for index, (label, value) in enumerate(values):
            x, height = 20 + index * width, 245 * value / maximum
            canvas.create_rectangle(x, 290-height, x+width-5, 290, fill=ACCENT, outline="")
            canvas.create_text(x + width / 2, 305, anchor="n", text=f"{label[0].replace('Controller', '')}\n{label[1]}", fill=MUTED, width=width, font=("TkDefaultFont", 7))
            canvas.create_text(x + width / 2, 282-height, anchor="s", text=f"{value:.1f}", fill=TEXT, font=("TkDefaultFont", 8, "bold"))
        tree.delete(*tree.get_children())
        for (controller, scenario), _ in values:
            averages = {name: sum(float(row.get(name) or 0) for row in rows if (row["controller"], row["scenario"]) == (controller, scenario)) / counts[(controller, scenario)] for name in METRICS}
            tree.insert("", "end", values=(controller, scenario, f"{averages['average_wait_s']:.1f}", f"{averages['vehicles_passed_per_hour']:.1f}", f"{averages['average_ambulance_delay_s']:.1f}"))
    metric.trace_add("write", draw); draw()
    return window


def open_learning_curve(parent, path="training/training_history.csv"):
    """Draw the saved training reward history, without inventing missing data."""
    import tkinter as tk
    rows = load_results(path)
    window = tk.Toplevel(parent)
    window.title("Smart Traffic Control Center — Learning Curve")
    window.configure(background=BG)
    window.geometry("920x680")
    if not rows:
        tk.Label(window, text=f"No training history at {path}.", bg=BG, fg=TEXT, padx=24, pady=24).pack()
        return window
    tk.Label(window, text="LEARNING CURVE", bg=BG, fg=TEXT, font=("TkDefaultFont", 15, "bold")).pack(anchor="w", padx=18, pady=(16, 6))
    canvas = tk.Canvas(window, height=560, background=CARD, highlightthickness=0); canvas.pack(fill="both", expand=True, padx=18, pady=(0, 18))
    metrics = (("reward", "TRAINING REWARD", ACCENT), ("average_wait_s", "AVERAGE WAITING TIME", SUCCESS), ("epsilon", "EXPLORATION (EPSILON)", "#fbbf24"))
    for index, (field, label, colour) in enumerate(metrics):
        points = [(float(row["episode"]), float(row[field])) for row in rows if row.get(field) not in (None, "")]
        if not points:
            continue
        top, bottom = 32 + index * 175, 155 + index * 175
        maximum = max(abs(value) for _, value in points) or 1
        canvas.create_text(16, top, anchor="nw", text=label, fill=TEXT, font=("TkDefaultFont", 9, "bold"))
        canvas.create_line(46, bottom, 875, bottom, fill="#334155")
        previous = None
        for episode, value in points:
            point = (46 + 829 * episode / points[-1][0], (top + bottom) / 2 - ((bottom - top - 28) / 2) * value / maximum)
            if previous:
                canvas.create_line(*previous, *point, fill=colour, width=2)
            previous = point
        canvas.create_text(875, bottom + 8, anchor="ne", text=f"Episode {int(points[-1][0])}", fill=MUTED, font=("TkDefaultFont", 8))
    return window
