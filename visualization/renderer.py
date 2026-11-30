"""Read-only Tk canvas renderer for a four-way simulation state."""
from __future__ import annotations

from config import ROAD_LENGTH


class JunctionRenderer:
    def __init__(self, canvas):
        self.canvas = canvas

    def draw(self, simulation) -> None:
        """Render state only; this method never calls simulation.step or spawn."""
        canvas = self.canvas
        width, height = max(canvas.winfo_width(), 420), max(canvas.winfo_height(), 420)
        cx, cy, scale = width / 2, height / 2, min(width, height) / 420
        canvas.delete("all")
        canvas.create_rectangle(cx - 48 * scale, 0, cx + 48 * scale, height, fill="#42464d", outline="")
        canvas.create_rectangle(0, cy - 48 * scale, width, cy + 48 * scale, fill="#42464d", outline="")
        for x, y, dx, dy, road in ((cx - 14*scale, cy, 0, -1, "North"), (cx + 14*scale, cy, 0, 1, "South"),
                                   (cx, cy + 14*scale, -1, 0, "East"), (cx, cy - 14*scale, 1, 0, "West")):
            for vehicle in simulation.roads[road].all_vehicles():
                distance = min(ROAD_LENGTH, max(0, -vehicle.position)) * scale
                px, py = x + dx * distance, y + dy * distance
                colour = "#ef4444" if vehicle.is_ambulance else "#38bdf8"
                canvas.create_rectangle(px - 5*scale, py - 8*scale, px + 5*scale, py + 8*scale, fill=colour, outline="white")
        state = simulation.get_state()
        canvas.create_text(10, 10, anchor="nw", fill="white", text=f"{state['phase']}  {state['current_green']} green")
        canvas.create_text(10, 30, anchor="nw", fill="white", text=f"NS {state['ns_queue']}  EW {state['ew_queue']}")
