from enum import Enum
from math import ceil

from config import ALL_RED_DURATION, GREEN_DURATION, MIN_GREEN_BEFORE_PREEMPT, YELLOW_DURATION


class Phase(str, Enum):
    NS_GREEN = "NS_GREEN"
    EW_GREEN = "EW_GREEN"
    YELLOW = "YELLOW"
    ALL_RED = "ALL_RED"


class TrafficSignal:
    """The authoritative, rendering-independent traffic-signal state machine."""

    _AXES = ("NS", "EW")

    def __init__(self, initial_axis="NS"):
        if initial_axis not in self._AXES:
            raise ValueError("initial_axis must be NS or EW")
        self.green_axis = initial_axis
        self.phase = Phase.NS_GREEN if initial_axis == "NS" else Phase.EW_GREEN
        self.phase_elapsed = 0.0
        self.green_elapsed = 0.0
        self.pending_axis = None
        self._clearance_target = None
        self.switches = 0

    def is_green(self, axis):
        if axis not in self._AXES:
            raise ValueError("axis must be NS or EW")
        return self.phase == (Phase.NS_GREEN if axis == "NS" else Phase.EW_GREEN)

    def vehicle_green_axis(self):
        return self.green_axis if self.phase in (Phase.NS_GREEN, Phase.EW_GREEN) else None

    @property
    def phase_duration(self):
        if self.phase in (Phase.NS_GREEN, Phase.EW_GREEN):
            return GREEN_DURATION
        return YELLOW_DURATION if self.phase == Phase.YELLOW else ALL_RED_DURATION

    @property
    def remaining_time(self):
        """Authoritative seconds left in the current signal phase."""
        return max(0.0, self.phase_duration - self.phase_elapsed)

    @property
    def countdown_seconds(self):
        """Display countdown rounded up so a partial second remains visible."""
        return int(ceil(max(0.0, self.remaining_time - 1e-9)))

    def request_axis(self, axis):
        if axis not in self._AXES:
            raise ValueError("axis must be NS or EW")
        self.pending_axis = axis

    def update(self, dt, requested_axis=None, ambulance_axis=None, max_wait_axis=None):
        """Advance by simulation time; every axis change passes yellow/all-red."""
        if dt <= 0:
            raise ValueError("dt must be positive")
        if requested_axis is not None:
            self.request_axis(requested_axis)
        if ambulance_axis not in (None, *self._AXES):
            raise ValueError("ambulance_axis must be NS, EW or None")
        if max_wait_axis not in (None, *self._AXES):
            raise ValueError("max_wait_axis must be NS, EW or None")

        self.phase_elapsed += dt
        if self.phase in (Phase.NS_GREEN, Phase.EW_GREEN):
            self.green_elapsed += dt
            self._update_green(ambulance_axis, max_wait_axis)
        elif self.phase == Phase.YELLOW:
            # An emergency arriving during clearance can choose its destination,
            # but cannot shorten either clearance phase.
            if ambulance_axis is not None:
                self._clearance_target = ambulance_axis
            if self.phase_elapsed + 1e-9 >= YELLOW_DURATION:
                self.phase = Phase.ALL_RED
                self.phase_elapsed = 0.0
        elif self.phase == Phase.ALL_RED:
            if ambulance_axis is not None:
                self._clearance_target = ambulance_axis
            if self.phase_elapsed + 1e-9 >= ALL_RED_DURATION:
                target = self._clearance_target or self.green_axis
                changed = target != self.green_axis
                self.green_axis = target
                self.phase = Phase.NS_GREEN if target == "NS" else Phase.EW_GREEN
                self.phase_elapsed = 0.0
                self.green_elapsed = 0.0
                self.pending_axis = None
                self._clearance_target = None
                self.switches += int(changed)

    def _update_green(self, ambulance_axis, max_wait_axis):
        if ambulance_axis == self.green_axis:
            # An ambulance already receiving green never causes a needless turn.
            self.pending_axis = self.green_axis
        elif ambulance_axis is not None:
            self.pending_axis = ambulance_axis
            if self.green_elapsed + 1e-9 >= MIN_GREEN_BEFORE_PREEMPT:
                self._start_clearance(ambulance_axis)
                return

        if self.green_elapsed + 1e-9 < GREEN_DURATION:
            return

        opposite_axis = "EW" if self.green_axis == "NS" else "NS"
        target = ambulance_axis or max_wait_axis or self.pending_axis or opposite_axis
        if target != self.green_axis:
            self._start_clearance(target)
        else:
            self.green_elapsed = 0.0
            self.pending_axis = None

    def _start_clearance(self, target):
        if target not in self._AXES:
            raise ValueError("target must be NS or EW")
        self._clearance_target = target
        self.phase = Phase.YELLOW
        self.phase_elapsed = 0.0
        self.green_elapsed = 0.0

    def force_safe_switch(self, target):
        """Compatibility helper that starts, but never bypasses, clearance."""
        if target not in self._AXES:
            raise ValueError("target must be NS or EW")
        if target != self.green_axis and self.phase in (Phase.NS_GREEN, Phase.EW_GREEN):
            self._start_clearance(target)


class SignalController(TrafficSignal):
    """Legacy adapter for callers that still use ``step`` and green-axis lookup."""

    def step(self, dt, current_time=None, pedestrians=None, ambulance_axis=None):
        self.update(dt, ambulance_axis=ambulance_axis)

    def pedestrian_walk_active(self):
        return False
