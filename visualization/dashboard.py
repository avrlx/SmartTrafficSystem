"""Professional, read-only visual comparison for existing traffic controllers."""
from __future__ import annotations

import argparse
from pathlib import Path
import time
import tkinter as tk
from tkinter import ttk

from config import GREEN_DURATION, ROADS, TIME_STEP
from controllers.fixed_timer import FixedTimerController
from controllers.q_learning import QLearningController
from simulation.traffic import TrafficSimulation
from training.scenarios import SCENARIO_NAMES, get_scenario
from visualization.renderer import JunctionRenderer
from visualization.results import open_learning_curve, open_results_window


BG, CARD, CARD_ALT, TEXT, MUTED, ACCENT, SUCCESS, DANGER = (
    "#08111f", "#101c2d", "#16253a", "#f8fafc", "#94a3b8", "#38bdf8", "#34d399", "#fb7185"
)


def _configure_theme(root):
    root.configure(background=BG)
    style = ttk.Style(root)
    style.theme_use("clam")
    style.configure("TCombobox", fieldbackground=CARD_ALT, background=CARD_ALT, foreground=TEXT, arrowcolor=TEXT, padding=5)
    style.map("TCombobox", fieldbackground=[("readonly", CARD_ALT)], foreground=[("readonly", TEXT)])
    palettes = {
        "Default": (CARD_ALT, "#263b57", "#0f172a"),
        "Primary": ("#0369a1", "#0284c7", "#075985"),
        "Success": ("#15803d", "#16a34a", "#166534"),
        "Warning": ("#b45309", "#d97706", "#92400e"),
        "Danger": ("#9f1239", "#be123c", "#881337"),
    }
    for name, (normal, hover, pressed) in palettes.items():
        button_style = f"Traffic.{name}.TButton"
        style.configure(button_style, background=normal, foreground=TEXT, borderwidth=0,
                        padding=(12, 7), font=("TkDefaultFont", 9, "bold"))
        style.map(button_style, background=[("pressed", pressed), ("active", hover), ("disabled", "#475569")],
                  foreground=[("disabled", "#cbd5e1")])


def _button(parent, text, command, kind="default"):
    return ttk.Button(parent, text=text, command=command, style=f"Traffic.{kind.title()}.TButton")


class SimulationPanel:
    """One controller and simulation pair; it owns neither traffic nor physics."""

    def __init__(self, parent, title, controller, schedule, accent):
        self.controller, self.schedule = controller, tuple(schedule)
        self.simulation = TrafficSimulation(arrival_schedule=self.schedule,
                                            ambulance_priority=not isinstance(controller, FixedTimerController))
        self.requested_axis, self.steps = None, 0
        self.frame = tk.Frame(parent, bg=CARD, highlightbackground="#20324a", highlightthickness=1)
        self.frame.pack(side="left", fill="both", expand=True, padx=7, pady=4)
        header = tk.Frame(self.frame, bg=CARD)
        header.pack(fill="x", padx=14, pady=(12, 7))
        tk.Label(header, text=title.upper(), bg=CARD, fg=TEXT, font=("TkDefaultFont", 12, "bold")).pack(side="left")
        tk.Label(header, text="● LIVE", bg=CARD, fg=accent, font=("TkDefaultFont", 8, "bold")).pack(side="right")
        self.canvas = tk.Canvas(self.frame, background=BG, height=390, highlightthickness=0)
        self.canvas.pack(fill="both", expand=True, padx=10)
        self.renderer = JunctionRenderer(self.canvas)
        self.status = tk.Label(self.frame, bg=CARD_ALT, fg=TEXT, justify="left", anchor="w", padx=12, pady=9,
                               font=("TkDefaultFont", 9), wraplength=550)
        self.status.pack(fill="x", padx=10, pady=10)

    def reset(self):
        if hasattr(self.controller, "reset"):
            self.controller.reset()
        self.simulation = TrafficSimulation(arrival_schedule=self.schedule,
                                            ambulance_priority=not isinstance(self.controller, FixedTimerController))
        self.requested_axis, self.steps = None, 0

    def step(self):
        if self.steps % max(1, round(GREEN_DURATION / TIME_STEP)) == 0:
            state = self.simulation.get_state()
            if isinstance(self.controller, QLearningController):
                self.requested_axis = self.controller.choose_next_axis(state, explore=False)
            else:
                self.requested_axis = self.controller.choose_next_axis(state)
        self.simulation.step(self.requested_axis)
        self.steps += 1

    def _schedule_status(self):
        if not self.schedule:
            return "NO SCHEDULED ARRIVALS"
        if self.simulation.time < self.schedule[-1].time_s:
            return "SCHEDULE ACTIVE"
        remaining = self.simulation.vehicle_accounting()["remaining"]
        return "ARRIVALS COMPLETE • CLEARING TRAFFIC" if remaining else "SIMULATION COMPLETE"

    def redraw(self):
        self.renderer.draw(self.simulation)
        metrics, state = self.simulation.get_metrics(), self.simulation.get_state()
        ambulance = state["ambulance_axis"] or "none"
        self.status.configure(text=(
            f"{self._schedule_status()}   |   t={state['time']:.1f}s   |   {state['phase'].replace('_', ' ')} — {state['countdown_seconds']:02d}s remaining\n"
            f"NS QUEUE  {state['ns_queue']}     EW QUEUE  {state['ew_queue']}     "
            f"VEHICLES PASSED  {metrics['total_vehicles_passed']}\n"
            f"AVG WAIT  {metrics['average_vehicle_wait']:.1f}s     AMBULANCE  {ambulance.upper()} ({state['ambulance_road'] or 'inactive'})     "
            f"PRIORITY  {state['ambulance_priority_status'].upper()}     PASSED  {state['ambulance_passed']}"
        ))


class Dashboard:
    """A fixed-step exhibition UI; canvases observe independent fair simulations."""

    def __init__(self, root, scenario_name="normal", seed=42):
        self.root, self.seed, self.paused, self.speed = root, seed, False, 1
        self.manual_ambulance_index = 0
        self.accumulator, self.last_clock = 0.0, time.perf_counter()
        root.title("Smart Traffic Control Center")
        root.minsize(1000, 700)
        root.geometry("1360x820")
        _configure_theme(root)
        self.scenario_name = tk.StringVar(value=scenario_name)
        self.status_var = tk.StringVar(value="● RUNNING")
        self.speed_var = tk.StringVar(value="×1 SPEED")
        self.message_var = tk.StringVar()
        self._build_header()
        self.content = tk.Frame(root, bg=BG)
        self.content.pack(fill="both", expand=True, padx=14, pady=(2, 8))
        self._build_ai_panel()
        self.reset()
        root.protocol("WM_DELETE_WINDOW", root.destroy)
        self.tick()

    def _build_header(self):
        header = tk.Frame(self.root, bg="#0d1829", padx=16, pady=12)
        header.pack(fill="x")
        title = tk.Frame(header, bg="#0d1829")
        title.pack(side="left")
        tk.Label(title, text="SMART TRAFFIC CONTROL CENTER", bg="#0d1829", fg=TEXT,
                 font=("TkDefaultFont", 17, "bold")).pack(anchor="w")
        tk.Label(title, text="AI-POWERED TRAFFIC MANAGEMENT SYSTEM", bg="#0d1829", fg=ACCENT,
                 font=("TkDefaultFont", 8, "bold")).pack(anchor="w")
        metadata = tk.Frame(header, bg="#0d1829")
        metadata.pack(side="right")
        scenario_box = ttk.Combobox(metadata, values=SCENARIO_NAMES, textvariable=self.scenario_name, state="readonly", width=11)
        scenario_box.pack(side="left", padx=5)
        scenario_box.bind("<<ComboboxSelected>>", lambda _event: self.reset())
        tk.Label(metadata, textvariable=self.status_var, bg="#0d1829", fg=SUCCESS, font=("TkDefaultFont", 8, "bold")).pack(side="left", padx=9)
        tk.Label(metadata, textvariable=self.speed_var, bg="#0d1829", fg=MUTED, font=("TkDefaultFont", 8, "bold")).pack(side="left", padx=8)
        _button(metadata, "RESET", self.reset, "danger").pack(side="left", padx=(5, 0))

        nav = tk.Frame(self.root, bg=BG, padx=14, pady=8)
        nav.pack(fill="x")
        _button(nav, "LIVE COMPARISON", self.show_live, "primary").pack(side="left", padx=(0, 5))
        _button(nav, "LEARNING CURVE", lambda: open_learning_curve(self.root)).pack(side="left", padx=5)
        _button(nav, "RESULTS / TRAINING", lambda: open_results_window(self.root)).pack(side="left", padx=5)
        tk.Label(nav, textvariable=self.message_var, bg=BG, fg=MUTED, font=("TkDefaultFont", 9)).pack(side="right")

        controls = tk.Frame(self.root, bg=BG, padx=14)
        controls.pack(fill="x", pady=(0, 8))
        self.pause_button = _button(controls, "PAUSE", self.toggle_pause, "warning")
        self.pause_button.pack(side="left", padx=(0, 5))
        _button(controls, "SINGLE STEP", self.single_step).pack(side="left", padx=5)
        _button(controls, "SPAWN AMBULANCE", self.spawn_ambulance, "danger").pack(side="left", padx=5)
        for speed in (1, 5, 20):
            _button(controls, f"×{speed} SPEED", lambda value=speed: self.set_speed(value)).pack(side="left", padx=5)

    def _build_ai_panel(self):
        panel = tk.Frame(self.root, bg=CARD, highlightbackground="#20324a", highlightthickness=1)
        panel.pack(fill="x", padx=21, pady=(0, 14))
        tk.Label(panel, text="CURRENT AI DECISION", bg=CARD, fg=ACCENT, font=("TkDefaultFont", 9, "bold")).pack(anchor="w", padx=14, pady=(10, 0))
        self.explanation = tk.Label(panel, bg=CARD, fg=TEXT, justify="left", anchor="w", wraplength=1250,
                                    font=("TkDefaultFont", 10))
        self.explanation.pack(fill="x", padx=14, pady=(3, 11))

    def _learning_controller(self):
        controller, path = QLearningController(epsilon=0), Path("training/q_table.json")
        if path.exists():
            try:
                controller.load(path)
            except ValueError as error:
                self.message_var.set(f"Invalid Q-table: {error}")
            else:
                self.message_var.set("Loaded trained Q-table")
        else:
            self.message_var.set("Q-table missing: deterministic untrained fallback")
        return controller

    def reset(self):
        for widget in self.content.winfo_children():
            widget.destroy()
        schedule = get_scenario(self.scenario_name.get()).generate_schedule(self.seed)
        self.left = SimulationPanel(self.content, "Fixed Timer", FixedTimerController(), schedule, "#fbbf24")
        self.right = SimulationPanel(self.content, "Learning Light (Q-Learning)", self._learning_controller(), schedule, ACCENT)
        self.paused, self.accumulator = False, 0.0
        self.pause_button.configure(text="PAUSE", style="Traffic.Warning.TButton")
        self.status_var.set("● RUNNING")
        self.redraw()

    def show_live(self):
        self.message_var.set("Live comparison active")
        self.content.focus_set()

    def toggle_pause(self):
        self.paused = not self.paused
        self.pause_button.configure(text="START / RESUME" if self.paused else "PAUSE",
                                    style="Traffic.Success.TButton" if self.paused else "Traffic.Warning.TButton")
        self.status_var.set("Ⅱ PAUSED" if self.paused else "● RUNNING")

    def set_speed(self, speed):
        self.speed = speed
        self.speed_var.set(f"×{speed} SPEED")
        self.message_var.set(f"Simulation speed set to ×{speed}")

    def single_step(self):
        if not self.paused:
            self.toggle_pause()
        self._step_both()
        self.redraw()

    def spawn_ambulance(self):
        # User-requested event is injected identically into both comparison lanes.
        road = ROADS[self.manual_ambulance_index % len(ROADS)]
        self.manual_ambulance_index += 1
        for panel in (self.left, self.right):
            panel.simulation.spawn(road, ambulance=True)
        self.message_var.set(f"Spawned the same {road} ambulance in both simulations")

    def _step_both(self):
        self.left.step()
        self.right.step()

    def redraw(self):
        self.left.redraw()
        self.right.redraw()
        state, controller = self.right.simulation.get_state(), self.right.controller
        encoded = controller.get_state(state)
        values = controller.q_table.get(encoded)
        choice = self.right.requested_axis or state["current_green"]
        queue_difference = state["ns_queue"] - state["ew_queue"]
        override = state["safety_override"]
        if values is None:
            q_detail = "No learned Q-values for this state; Smart Rule fallback selected the next axis."
            reason = "NS has more queued traffic." if queue_difference > 0 else "EW has more queued traffic." if queue_difference < 0 else "Queues are balanced; the current axis is retained."
        else:
            q_detail = f"Q-values — NS: {values['NS']:.2f}, EW: {values['EW']:.2f}."
            reason = ("The queue guardrail corrected a learned action that contradicted a substantial queue difference."
                      if controller.last_decision_source == "queue guardrail"
                      else f"The learned policy assigns the higher value to {choice}.")
        safety = (f"SAFETY OVERRIDE: {override['reason']} → {override['axis']}."
                  if override else "Safety override: none.")
        left_wait = self.left.simulation.get_metrics()["average_vehicle_wait"]
        right_wait = self.right.simulation.get_metrics()["average_vehicle_wait"]
        leader = "Tied" if left_wait == right_wait else "Learning Light" if right_wait < left_wait else "Fixed Timer"
        decision = "keeps the current axis" if choice == state["current_green"] else f"requests a safe switch to {choice}"
        self.explanation.configure(text=(
            f"CURRENT SIGNAL: {state['phase'].replace('_', ' ')} ({state['current_green']})   |   NEXT SELECTED AXIS: {choice}\n"
            f"North: {state['queues']['North']}  South: {state['queues']['South']}  East: {state['queues']['East']}  West: {state['queues']['West']}   |   "
            f"NS axis: {state['ns_queue']}  EW axis: {state['ew_queue']}  Difference: {queue_difference:+d}\n"
            f"Learning Light {decision}. {reason} {q_detail} Ambulance priority: {state['ambulance_axis'] or 'none'} "
            f"from {', '.join(state['ambulance_roads']) or 'no active approach'}; waiting {state['ambulance_wait_time']:.1f}s; "
            f"{state['ambulance_priority_status']}. {safety} "
            f"Leader on average waiting time: {leader}."
        ))

    def tick(self):
        now = time.perf_counter()
        elapsed, self.last_clock = now - self.last_clock, now
        if not self.paused:
            self.accumulator += elapsed * self.speed
            steps = 0
            while self.accumulator >= TIME_STEP and steps < 100:
                self._step_both()
                self.accumulator -= TIME_STEP
                steps += 1
        self.redraw()
        self.root.after(16, self.tick)


class DebugViewer:
    """One-panel, read-only simulation viewer for inspecting controller state."""

    def __init__(self, root, scenario_name="normal", seed=42):
        self.root, self.paused, self.speed = root, False, 1
        self.accumulator, self.last_clock = 0.0, time.perf_counter()
        root.title("Smart Traffic Light Debug Viewer")
        _configure_theme(root)
        controls = tk.Frame(root, bg=BG, padx=8, pady=8)
        controls.pack(fill="x")
        _button(controls, "RESET", self.reset).pack(side="left")
        _button(controls, "PAUSE", self.toggle_pause).pack(side="left", padx=3)
        _button(controls, "STEP", self.single_step).pack(side="left", padx=3)
        for speed in (1, 5, 20):
            _button(controls, f"×{speed}", lambda value=speed: self.set_speed(value)).pack(side="left", padx=3)
        self.panel = SimulationPanel(root, "Fixed Timer Debug", FixedTimerController(), get_scenario(scenario_name).generate_schedule(seed), ACCENT)
        root.protocol("WM_DELETE_WINDOW", root.destroy)
        self.tick()

    def toggle_pause(self): self.paused = not self.paused
    def set_speed(self, speed): self.speed = speed
    def reset(self): self.panel.reset(); self.accumulator = 0.0; self.panel.redraw()
    def single_step(self):
        if self.paused:
            self.panel.step(); self.panel.redraw()
    def tick(self):
        now = time.perf_counter()
        elapsed, self.last_clock = now - self.last_clock, now
        if not self.paused:
            self.accumulator += elapsed * self.speed
            steps = 0
            while self.accumulator >= TIME_STEP and steps < 100:
                self.panel.step(); self.accumulator -= TIME_STEP; steps += 1
        self.panel.redraw(); self.root.after(16, self.tick)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--scenario", choices=SCENARIO_NAMES, default="normal")
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--viewer", action="store_true")
    args = parser.parse_args()
    root = tk.Tk()
    (DebugViewer if args.viewer else Dashboard)(root, args.scenario, args.seed)
    root.mainloop()


if __name__ == "__main__":
    main()
