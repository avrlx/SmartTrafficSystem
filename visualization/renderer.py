"""Read-only Tk canvas renderer for the four-way simulation state."""
from __future__ import annotations

from config import CAR_LENGTH, ROAD_LENGTH


class JunctionRenderer:
    """Draw a top-down junction without advancing or otherwise changing it."""

    _CAR_COLOURS = ("#38bdf8", "#a78bfa", "#2dd4bf", "#f59e0b")
    _VISIBLE_APPROACH_M = 75.0

    def __init__(self, canvas):
        self.canvas = canvas

    @staticmethod
    def _points(px, py, forward, right, length, width):
        """Return a small car silhouette whose nose is at ``px, py``."""
        fx, fy, rx, ry = *forward, *right
        return (
            px + fx * length, py + fy * length,
            px + fx * length * .45 + rx * width, py + fy * length * .45 + ry * width,
            px - fx * length + rx * width, py - fy * length + ry * width,
            px - fx * length - rx * width, py - fy * length - ry * width,
            px + fx * length * .45 - rx * width, py + fy * length * .45 - ry * width,
        )

    def _signal_head(self, x, y, axis, phase, scale):
        canvas = self.canvas
        active = "green" if phase == f"{axis}_GREEN" else "yellow" if phase == "YELLOW" and axis == self._yellow_axis else "red"
        radius, gap = 6 * scale, 17 * scale
        canvas.create_rectangle(x - 10 * scale, y - 12 * scale, x + 10 * scale, y + 2 * gap, fill="#080d18", outline="#64748b")
        for index, (name, colour) in enumerate((("red", "#ff4d5f"), ("yellow", "#fbbf24"), ("green", "#34d399"))):
            cy = y + index * gap
            is_active = active == name
            if is_active:
                canvas.create_oval(x - radius * 1.55, cy - radius * 1.55, x + radius * 1.55, cy + radius * 1.55,
                                   fill=colour, outline="")
            canvas.create_oval(x - radius, cy - radius, x + radius, cy + radius,
                               fill=colour if is_active else "#263244", outline="")

    def _vehicle(self, vehicle, px, py, forward, pixels_per_world, simulation_time):
        canvas = self.canvas
        right = (-forward[1], forward[0])
        # Position and silhouette now use the same world-to-screen scale.  A
        # 4.5 m car therefore remains shorter than the 6.5 m queue spacing.
        length = CAR_LENGTH * pixels_per_world / 2
        width = max(1.2, length * .55)
        body_x, body_y = px - forward[0] * length, py - forward[1] * length
        ambulance = vehicle.is_ambulance
        colour = "#f8fafc" if ambulance else self._CAR_COLOURS[vehicle.vehicle_id % len(self._CAR_COLOURS)]
        canvas.create_polygon(*self._points(body_x, body_y, forward, right, length, width), fill=colour, outline="#e2e8f0", width=1)
        windshield = self._points(body_x + forward[0] * length * .2, body_y + forward[1] * length * .2, forward, right, length * .24, width * .78)
        canvas.create_polygon(*windshield, fill="#0f2742", outline="")
        if ambulance:
            canvas.create_line(body_x - right[0] * width, body_y - right[1] * width, body_x + right[0] * width, body_y + right[1] * width,
                               fill="#ef4444", width=2)
            if int(simulation_time * 4) % 2 == 0:
                canvas.create_oval(body_x - width, body_y - width, body_x + width, body_y + width, fill="#ff2d55", outline="")

    @staticmethod
    def _transit_position(vehicle, cx, cy, intersection_half, width, height, scale):
        """Map the simulation-owned outbound distance to a straight-through lane."""
        lanes = {
            "North": ((cx - 22 * scale, cy - intersection_half), (cx - 22 * scale, cy + intersection_half), (cx - 22 * scale, height)),
            "South": ((cx + 22 * scale, cy + intersection_half), (cx + 22 * scale, cy - intersection_half), (cx + 22 * scale, 0)),
            "East": ((cx + intersection_half, cy + 22 * scale), (cx - intersection_half, cy + 22 * scale), (0, cy + 22 * scale)),
            "West": ((cx - intersection_half, cy - 22 * scale), (cx + intersection_half, cy - 22 * scale), (width, cy - 22 * scale)),
        }
        start, middle, end = lanes[vehicle.road]
        crossing_distance = ROAD_LENGTH * .4
        fraction = min(1.0, vehicle.position / crossing_distance)
        if vehicle.position <= crossing_distance:
            px = start[0] + (middle[0] - start[0]) * fraction
            py = start[1] + (middle[1] - start[1]) * fraction
            dx, dy = middle[0] - start[0], middle[1] - start[1]
        else:
            fraction = min(1.0, (vehicle.position - crossing_distance) / ROAD_LENGTH)
            px = middle[0] + (end[0] - middle[0]) * fraction
            py = middle[1] + (end[1] - middle[1]) * fraction
            dx, dy = end[0] - middle[0], end[1] - middle[1]
        magnitude = max(1.0, (dx * dx + dy * dy) ** .5)
        return px, py, (dx / magnitude, dy / magnitude)

    def draw(self, simulation) -> None:
        """Render the current state only; this method never steps or spawns."""
        canvas = self.canvas
        width, height = max(canvas.winfo_width(), 420), max(canvas.winfo_height(), 420)
        scale = min(width, height) / 520
        cx, cy = width / 2, height / 2
        road_half, intersection_half = 67 * scale, 57 * scale
        canvas.delete("all")
        canvas.create_rectangle(0, 0, width, height, fill="#24563b", outline="")
        # Lightweight streetscape; it stays outside the carriageway and never
        # competes with moving traffic or signal information.
        sidewalk = 16 * scale
        canvas.create_rectangle(cx - road_half - sidewalk, 0, cx - road_half, height, fill="#b7c0c9", outline="#8d99a6")
        canvas.create_rectangle(cx + road_half, 0, cx + road_half + sidewalk, height, fill="#b7c0c9", outline="#8d99a6")
        canvas.create_rectangle(0, cy - road_half - sidewalk, width, cy - road_half, fill="#b7c0c9", outline="#8d99a6")
        canvas.create_rectangle(0, cy + road_half, width, cy + road_half + sidewalk, fill="#b7c0c9", outline="#8d99a6")
        for x, y in ((14 * scale, 28 * scale), (width - 58 * scale, 28 * scale),
                     (14 * scale, height - 74 * scale), (width - 58 * scale, height - 74 * scale)):
            canvas.create_rectangle(x, y, x + 44 * scale, y + 38 * scale, fill="#52657a", outline="#9fb0c3")
            canvas.create_rectangle(x + 8 * scale, y + 9 * scale, x + 18 * scale, y + 18 * scale, fill="#fbbf24", outline="")
            canvas.create_rectangle(x + 26 * scale, y + 9 * scale, x + 36 * scale, y + 18 * scale, fill="#fbbf24", outline="")
        for x, y in ((cx - road_half - 31 * scale, cy - road_half - 28 * scale),
                     (cx + road_half + 31 * scale, cy - road_half - 28 * scale),
                     (cx - road_half - 31 * scale, cy + road_half + 28 * scale),
                     (cx + road_half + 31 * scale, cy + road_half + 28 * scale)):
            canvas.create_rectangle(x - scale, y, x + scale, y + 15 * scale, fill="#334155", outline="")
            canvas.create_oval(x - 9 * scale, y - 16 * scale, x + 9 * scale, y + 2 * scale, fill="#2e8b57", outline="#166534")
        for x, y in ((cx - road_half - 8 * scale, cy - intersection_half - 24 * scale),
                     (cx + road_half + 8 * scale, cy + intersection_half + 24 * scale),
                     (cx + intersection_half + 24 * scale, cy - road_half - 8 * scale),
                     (cx - intersection_half - 24 * scale, cy + road_half + 8 * scale)):
            canvas.create_line(x, y, x, y - 18 * scale, fill="#475569", width=max(1, round(2 * scale)))
            canvas.create_oval(x - 4 * scale, y - 22 * scale, x + 4 * scale, y - 14 * scale, fill="#fde68a", outline="")
        canvas.create_rectangle(cx - road_half, 0, cx + road_half, height, fill="#303844", outline="#667085")
        canvas.create_rectangle(0, cy - road_half, width, cy + road_half, fill="#303844", outline="#667085")
        canvas.create_rectangle(cx - intersection_half, cy - intersection_half, cx + intersection_half, cy + intersection_half,
                                fill="#3c4654", outline="#94a3b8")

        # Dividers and stop lines make incoming lanes legible at a glance.
        dash = 16 * scale
        for start, end in ((0, cy - intersection_half), (cy + intersection_half, height)):
            position = start
            while position < end:
                canvas.create_line(cx, position, cx, min(position + dash, end), fill="#cbd5e1", width=max(1, round(scale)))
                position += dash * 2
        for start, end in ((0, cx - intersection_half), (cx + intersection_half, width)):
            position = start
            while position < end:
                canvas.create_line(position, cy, min(position + dash, end), cy, fill="#cbd5e1", width=max(1, round(scale)))
                position += dash * 2
        for x1, y1, x2, y2 in ((cx-road_half, cy-intersection_half, cx+road_half, cy-intersection_half),
                               (cx-road_half, cy+intersection_half, cx+road_half, cy+intersection_half),
                               (cx-intersection_half, cy-road_half, cx-intersection_half, cy+road_half),
                               (cx+intersection_half, cy-road_half, cx+intersection_half, cy+road_half)):
            canvas.create_line(x1, y1, x2, y2, fill="white", width=max(2, round(2 * scale)))
        for offset in (-1, 1):
            for stripe in range(5):
                shift = (-42 + stripe * 18) * scale
                if offset < 0:
                    canvas.create_rectangle(cx + shift, cy - intersection_half - 12 * scale, cx + shift + 9 * scale, cy - intersection_half - 2 * scale, fill="#e2e8f0", outline="")
                    canvas.create_rectangle(cx + shift, cy + intersection_half + 2 * scale, cx + shift + 9 * scale, cy + intersection_half + 12 * scale, fill="#e2e8f0", outline="")
                else:
                    canvas.create_rectangle(cx - intersection_half - 12 * scale, cy + shift, cx - intersection_half - 2 * scale, cy + shift + 9 * scale, fill="#e2e8f0", outline="")
                    canvas.create_rectangle(cx + intersection_half + 2 * scale, cy + shift, cx + intersection_half + 12 * scale, cy + shift + 9 * scale, fill="#e2e8f0", outline="")

        canvas.create_text(cx, cy, text="SMART\nJUNCTION", fill="#cbd5e1", font=("TkDefaultFont", max(7, round(7 * scale)), "bold"))
        label_offset = 19 * scale
        for text, x, y in (("NORTH ↓", cx, label_offset), ("SOUTH ↑", cx, height-label_offset),
                           ("WEST →", label_offset * 1.5, cy), ("EAST ←", width-label_offset * 1.5, cy)):
            canvas.create_text(x, y, text=text, fill="#94a3b8", font=("TkDefaultFont", max(7, round(7 * scale)), "bold"))

        state = simulation.get_state()
        self._yellow_axis = simulation.signal.green_axis
        for x, y, axis in ((cx-road_half-12*scale, cy-intersection_half-28*scale, "NS"),
                           (cx+road_half+12*scale, cy+intersection_half-8*scale, "NS"),
                           (cx+intersection_half+28*scale, cy-road_half-12*scale, "EW"),
                           (cx-intersection_half-28*scale, cy+road_half+12*scale, "EW")):
            self._signal_head(x, y, axis, state["phase"], scale)

        available = max(1, min(width, height) / 2 - intersection_half - 10 * scale)
        visible_approach = min(ROAD_LENGTH, self._VISIBLE_APPROACH_M)
        pixels_per_world = available / visible_approach
        lanes = {
            "North": (cx - 22 * scale, cy - intersection_half, (0, 1)),
            "South": (cx + 22 * scale, cy + intersection_half, (0, -1)),
            "East": (cx + intersection_half, cy + 22 * scale, (-1, 0)),
            "West": (cx - intersection_half, cy - 22 * scale, (1, 0)),
        }
        for road, (stop_x, stop_y, direction) in lanes.items():
            # Backlog has no road position yet, so it is represented by the queue metrics instead of overlapping cars.
            for vehicle in simulation.roads[road].vehicles:
                upstream_distance = max(0.0, -vehicle.position)
                # shortcut: the nearest 75 m is rendered, show long queues through the queue metric until a zoomable view is needed.
                if upstream_distance > visible_approach:
                    continue
                distance = upstream_distance / visible_approach * available
                self._vehicle(vehicle, stop_x - direction[0] * distance, stop_y - direction[1] * distance,
                              direction, pixels_per_world, state["time"])
        for vehicle in simulation.transit_vehicles:
            px, py, direction = self._transit_position(vehicle, cx, cy, intersection_half, width, height, scale)
            self._vehicle(vehicle, px, py, direction, pixels_per_world, state["time"])

        canvas.create_text(12, 12, anchor="nw", text=(
            f"{state['phase'].replace('_', ' ')}  •  {state['countdown_seconds']:02d}s remaining  •  "
            f"{state['current_green']} PRIORITY"),
                           fill="#f8fafc", font=("TkDefaultFont", max(8, round(9 * scale)), "bold"))
