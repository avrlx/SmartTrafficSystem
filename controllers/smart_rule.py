class SmartRuleController:
    """
    Smart Rule:
    Switch to the other axis only if its queue exceeds
    the current axis queue by the configured margin.
    """

    def __init__(self, margin=2):
        if margin < 0:
            raise ValueError("Margin cannot be negative.")

        self.margin = margin

    def choose_next_axis(self, state):
        """
        Expected state dictionary:
        {
            "ns_queue": 5,
            "ew_queue": 8,
            "current_green": "NS"
        }
        """

        if not isinstance(state, dict):
            return "NS"
        try:
            ns_queue = max(0.0, float(state.get("ns_queue", 0)))
            ew_queue = max(0.0, float(state.get("ew_queue", 0)))
        except (TypeError, ValueError):
            ns_queue = ew_queue = 0.0
        current_green = state.get("current_green", state.get("green_axis", "NS"))

        if current_green not in ("NS", "EW"):
            raise ValueError("current_green must be NS or EW.")

        if current_green == "NS":
            if ew_queue > ns_queue + self.margin:
                return "EW"
            return "NS"

        else:
            if ns_queue > ew_queue + self.margin:
                return "NS"
            return "EW"

class SmartRuleAmbulanceOverride:
    """
    Smart Rule with ambulance priority.

    If an ambulance is detected, prioritize its axis.
    Otherwise, use the regular Smart Rule.
    """

    def __init__(self, margin=2):
        self.smart_rule = SmartRuleController(margin=margin)

    def choose_next_axis(self, state):
        if not isinstance(state, dict):
            return self.smart_rule.choose_next_axis(state)
        ambulance_axis = state.get("ambulance_axis")

        # Some adapters expose all detected ambulance axes. Keep current green
        # when possible; otherwise NS is the deterministic tie-breaker.
        axes = state.get("ambulance_axes")
        if isinstance(axes, (list, tuple, set)):
            valid_axes = [axis for axis in axes if axis in ("NS", "EW")]
            if valid_axes:
                current = state.get("current_green", state.get("green_axis"))
                ambulance_axis = current if current in valid_axes else sorted(valid_axes)[0]

        # Ambulance priority
        if ambulance_axis in ("NS", "EW"):
            return ambulance_axis

        # Normal smart rule when no ambulance is detected
        return self.smart_rule.choose_next_axis(state)
