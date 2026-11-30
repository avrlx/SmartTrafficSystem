class FixedTimerController:
    """
    Fixed-time traffic controller.

    NS gets 30 seconds of green (3 blocks of 10 seconds).
    EW gets 30 seconds of green (3 blocks of 10 seconds).

    The controller is called once every 10-second decision block.
    """

    def __init__(self):
        self.block_count = 0

    def choose_next_axis(self, state=None):
        """
        Returns the axis that should receive the next green.

        NS: blocks 0, 1, 2
        EW: blocks 3, 4, 5
        Then the cycle repeats.
        """

        block = self.block_count % 6

        if block < 3:
            axis = "NS"
        else:
            axis = "EW"

        self.block_count += 1

        return axis

    def reset(self):
        """Reset the controller to the beginning of its cycle."""
        self.block_count = 0