
from config import (
    GREEN_DURATION,
    YELLOW_DURATION,
    ALL_RED_DURATION,
    MAX_PEDESTRIAN_WAIT,
    MIN_GREEN_BEFORE_PREEMPT,
)


class SignalController:
    def __init__(self):
        self.phase = "NS_GREEN"
        self.phase_elapsed = 0.0

        self.next_vehicle_axis = "EW"

        self.ambulance_preemption = False
        self.ambulance_priority_axis = None

    def _set_phase(self, new_phase):
        self.phase = new_phase
        self.phase_elapsed = 0.0

    def vehicle_green_axis(self):
        if self.phase == "NS_GREEN":
            return "NS"

        if self.phase == "EW_GREEN":
            return "EW"

        return None

    def pedestrian_walk_active(self):
        return self.phase == "PED_WALK"

    def _start_vehicle_green(self, axis):
        self._set_phase(f"{axis}_GREEN")

    def _start_next_vehicle_phase(self):
        self._start_vehicle_green(self.next_vehicle_axis)

    def step(
        self,
        dt,
        current_time,
        pedestrians,
        ambulance_axis=None
    ):
        self.phase_elapsed += dt

        # Vehicle green
        if self.phase in ("NS_GREEN", "EW_GREEN"):
            current_axis = self.vehicle_green_axis()

            # Ambulance already has the active green.
            if ambulance_axis == current_axis:
                self.ambulance_preemption = True
                self.ambulance_priority_axis = current_axis

            # Hold ambulance green until it clears.
            if (
                self.ambulance_preemption
                and current_axis == self.ambulance_priority_axis
            ):
                if ambulance_axis != current_axis:
                    self.ambulance_preemption = False
                    self.ambulance_priority_axis = None

                    self.next_vehicle_axis = (
                        "EW" if current_axis == "NS" else "NS"
                    )
                    self._set_phase("YELLOW")
                    return

            # An ambulance on the conflicting axis needs priority.
            elif (
                ambulance_axis is not None
                and ambulance_axis != current_axis
                and self.phase_elapsed >= MIN_GREEN_BEFORE_PREEMPT
            ):
                self.next_vehicle_axis = ambulance_axis
                self.ambulance_preemption = True
                self.ambulance_priority_axis = ambulance_axis
                self._set_phase("YELLOW")
                return

            # Normal green duration.
            if self.phase_elapsed >= GREEN_DURATION:
                self.next_vehicle_axis = (
                    "EW" if current_axis == "NS" else "NS"
                )
                self._set_phase("YELLOW")

        # Yellow clearance
        elif self.phase == "YELLOW":
            if self.phase_elapsed >= YELLOW_DURATION:
                self._set_phase("ALL_RED")

        # All-red clearance
        elif self.phase == "ALL_RED":
            if self.phase_elapsed >= ALL_RED_DURATION:

                # Ambulances have priority over normal traffic
                # and pedestrian requests.
                if ambulance_axis is not None:
                    self.next_vehicle_axis = ambulance_axis
                    self.ambulance_priority_axis = ambulance_axis
                    self.ambulance_preemption = True
                    self._start_next_vehicle_phase()
                    return

                oldest_wait = pedestrians.oldest_wait(current_time)

                pedestrian_priority = (
                    pedestrians.has_demand()
                    and oldest_wait >= MAX_PEDESTRIAN_WAIT
                )

                if pedestrian_priority:
                    if pedestrians.start_walk(current_time):
                        self._set_phase("PED_WALK")
                    else:
                        self._start_next_vehicle_phase()
                else:
                    self._start_next_vehicle_phase()

        # Pedestrian phase
        elif self.phase == "PED_WALK":
            if not pedestrians.walking:
                # Extra all-red clearance after pedestrians finish.
                self._set_phase("ALL_RED")
