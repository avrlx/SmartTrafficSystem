"""Tk debug viewer and fair, side-by-side controller comparison dashboard."""
from __future__ import annotations

import argparse
from pathlib import Path
import time
import tkinter as tk
from tkinter import ttk

from config import GREEN_DURATION, TIME_STEP
from controllers.fixed_timer import FixedTimerController
from controllers.q_learning import QLearningController
from simulation.traffic import TrafficSimulation
from training.scenarios import Arrival, SCENARIO_NAMES, get_scenario
from visualization.renderer import JunctionRenderer
from visualization.results import open_learning_curve, open_results_window


class SimulationPanel:
    def __init__(self, parent, title, controller, schedule):
        self.controller, self.schedule = controller, tuple(schedule)
        self.simulation = TrafficSimulation(arrival_schedule=self.schedule)
        self.requested_axis, self.steps = None, 0
        frame = ttk.LabelFrame(parent, text=title, padding=4)
        frame.pack(side="left", fill="both", expand=True, padx=4)
        self.canvas = tk.Canvas(frame, background="#101827", height=360, highlightthickness=0)
        self.canvas.pack(fill="both", expand=True)
        self.renderer = JunctionRenderer(self.canvas)
        self.status = ttk.Label(frame, justify="left")
        self.status.pack(anchor="w")

    def reset(self):
        if hasattr(self.controller, "reset"):
            self.controller.reset()
        self.simulation = TrafficSimulation(arrival_schedule=self.schedule)
        self.requested_axis, self.steps = None, 0

    def step(self):
        if self.steps % max(1, round(GREEN_DURATION / TIME_STEP)) == 0:
            state = self.simulation.get_state()
            self.requested_axis = self.controller.choose_next_axis(state, explore=False) if isinstance(self.controller, QLearningController) else self.controller.choose_next_axis(state)
        self.simulation.step(self.requested_axis)
        self.steps += 1

    def redraw(self):
        self.renderer.draw(self.simulation)
        metrics, state = self.simulation.get_metrics(), self.simulation.get_state()
        self.status.configure(text=(f"t={state['time']:.1f}s  {state['phase']}\n"
                                    f"NS queue={state['ns_queue']}  EW queue={state['ew_queue']}\n"
                                    f"avg wait={metrics['average_vehicle_wait']:.1f}s  passed={metrics['total_vehicles_passed']}\n"
                                    f"ambulance={state['ambulance_axis'] or 'none'}  delay={metrics['average_ambulance_delay']:.1f}s"))


class Dashboard:
    """A fixed-step exhibition UI; canvases observe two independent simulations."""
    def __init__(self, root, scenario_name="normal", seed=42):
        self.root, self.seed, self.paused, self.speed = root, seed, False, 1
        self.accumulator, self.last_clock = 0.0, time.perf_counter()
        root.title("Smart Traffic Light Comparison")
        controls = ttk.Frame(root, padding=6); controls.pack(fill="x")
        self.scenario_name = tk.StringVar(value=scenario_name)
        ttk.Label(controls, text="Scenario").pack(side="left")
        ttk.Combobox(controls, values=SCENARIO_NAMES, textvariable=self.scenario_name, state="readonly", width=11).pack(side="left", padx=4)
        for label, callback in (("Reset", self.reset), ("Pause", self.toggle_pause), ("Step", self.single_step), ("Ambulance", self.spawn_ambulance), ("Results", lambda: open_results_window(root)), ("Learning curve", lambda: open_learning_curve(root))):
            ttk.Button(controls, text=label, command=callback).pack(side="left", padx=2)
        for speed in (1, 5, 20):
            ttk.Button(controls, text=f"×{speed}", command=lambda value=speed: self.set_speed(value)).pack(side="left", padx=2)
        self.message = ttk.Label(controls); self.message.pack(side="right")
        self.content = ttk.Frame(root); self.content.pack(fill="both", expand=True)
        self.explanation = ttk.Label(root, padding=6, justify="left", wraplength=850); self.explanation.pack(fill="x")
        self.reset()
        root.protocol("WM_DELETE_WINDOW", root.destroy)
        self.tick()

    def _learning_controller(self):
        controller, path = QLearningController(epsilon=0), Path("training/q_table.json")
        if path.exists():
            controller.load(path); self.message.configure(text="Loaded Q-table")
        else:
            self.message.configure(text="Q-table missing: using deterministic untrained fallback")
        return controller

    def reset(self):
        for widget in self.content.winfo_children(): widget.destroy()
        scenario = get_scenario(self.scenario_name.get())
        schedule = scenario.generate_schedule(self.seed)
        self.left = SimulationPanel(self.content, "Fixed Timer", FixedTimerController(), schedule)
        self.right = SimulationPanel(self.content, "Learning Light", self._learning_controller(), schedule)
        self.paused, self.accumulator = False, 0.0
        self.redraw()

    def toggle_pause(self): self.paused = not self.paused
    def set_speed(self, speed): self.speed = speed; self.message.configure(text=f"Speed ×{speed}")
    def single_step(self):
        if self.paused: self._step_both(); self.redraw()
    def spawn_ambulance(self):
        # User-requested event is injected identically into both comparison lanes.
        for panel in (self.left, self.right): panel.simulation.spawn("North", ambulance=True)
        self.message.configure(text="Spawned the same North ambulance in both simulations")

    def _step_both(self):
        self.left.step(); self.right.step()
    def redraw(self):
        self.left.redraw(); self.right.redraw()
        state, q = self.right.simulation.get_state(), self.right.controller
        values = q._get_q_values(q.get_state(state)) if q.q_table else None
        choice = self.right.requested_axis or state["current_green"]
        detail = f" Q-values: {values}." if values is not None else " No learned Q-values are available."
        better = "Learning Light" if self.right.simulation.get_metrics()["average_vehicle_wait"] < self.left.simulation.get_metrics()["average_vehicle_wait"] else "Fixed Timer"
        self.explanation.configure(text=(f"Currently ahead on average waiting time: {better}. NS queue {state['ns_queue']}; EW queue {state['ew_queue']}; "
                                         f"current green {state['current_green']}; ambulance {state['ambulance_axis'] or 'none'}; "
                                         f"Learning Light selected {choice}.{detail}"))
    def tick(self):
        now, elapsed = time.perf_counter(), None
        elapsed, self.last_clock = now - self.last_clock, now
        if not self.paused:
            self.accumulator += elapsed * self.speed
            steps = 0
            while self.accumulator >= TIME_STEP and steps < 100:
                self._step_both(); self.accumulator -= TIME_STEP
                steps += 1
        self.redraw()
        self.root.after(16, self.tick)


class DebugViewer:
    """One-panel, read-only simulation viewer for inspecting controller state."""
    def __init__(self, root, scenario_name="normal", seed=42):
        self.root, self.paused, self.speed = root, False, 1
        self.accumulator, self.last_clock = 0.0, time.perf_counter()
        root.title("Smart Traffic Light Debug Viewer")
        controls = ttk.Frame(root, padding=6); controls.pack(fill="x")
        ttk.Button(controls, text="Reset", command=self.reset).pack(side="left")
        ttk.Button(controls, text="Pause", command=self.toggle_pause).pack(side="left")
        ttk.Button(controls, text="Step", command=self.single_step).pack(side="left", padx=2)
        for speed in (1, 5, 20): ttk.Button(controls, text=f"×{speed}", command=lambda value=speed: self.set_speed(value)).pack(side="left", padx=2)
        self.panel = SimulationPanel(root, "Fixed Timer Debug", FixedTimerController(), get_scenario(scenario_name).generate_schedule(seed))
        root.protocol("WM_DELETE_WINDOW", root.destroy); self.tick()
    def toggle_pause(self): self.paused = not self.paused
    def set_speed(self, speed): self.speed = speed
    def reset(self): self.panel.reset(); self.accumulator = 0.0; self.panel.redraw()
    def single_step(self):
        if self.paused: self.panel.step(); self.panel.redraw()
    def tick(self):
        now, elapsed = time.perf_counter(), None
        elapsed, self.last_clock = now - self.last_clock, now
        if not self.paused:
            self.accumulator += elapsed * self.speed
            steps = 0
            while self.accumulator >= TIME_STEP and steps < 100:
                self.panel.step(); self.accumulator -= TIME_STEP; steps += 1
        self.panel.redraw(); self.root.after(16, self.tick)


def main():
    parser = argparse.ArgumentParser(); parser.add_argument("--scenario", choices=SCENARIO_NAMES, default="normal"); parser.add_argument("--seed", type=int, default=42); parser.add_argument("--viewer", action="store_true")
    args = parser.parse_args(); root = tk.Tk(); (DebugViewer if args.viewer else Dashboard)(root, args.scenario, args.seed); root.mainloop()


if __name__ == "__main__": main()
