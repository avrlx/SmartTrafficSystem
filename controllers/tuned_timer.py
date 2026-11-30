class TunedTimerController:
    """
    Configurable fixed-time controller.

    NS and EW durations are configured in 10-second blocks.
    The signal system handles clearance when the axis changes.
    """

    def __init__(self, ns_blocks=3, ew_blocks=3):
        if ns_blocks < 1 or ew_blocks < 1:
            raise ValueError("Green blocks must be at least 1.")

        self.ns_blocks = ns_blocks
        self.ew_blocks = ew_blocks
        self.total_blocks = ns_blocks + ew_blocks

        self.block_count = 0

    def choose_next_axis(self, state=None):
        """
        Returns NS for the configured NS blocks,
        then EW for the configured EW blocks.
        Repeats continuously.
        """

        position = self.block_count % self.total_blocks

        if position < self.ns_blocks:
            axis = "NS"
        else:
            axis = "EW"

        self.block_count += 1
        return axis

    def reset(self):
        """Reset the timing cycle."""
        self.block_count = 0