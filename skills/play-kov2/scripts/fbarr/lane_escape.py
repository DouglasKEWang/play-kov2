"""Reverse a blocked vertical dodge only while tracking the same threat."""
if __package__:
    from .pgm import DOWN, UP
else:
    from pgm import DOWN, UP


class LaneEscape:
    """Call once per evasive step, only when the hero is free to walk."""

    def __init__(self):
        self.last = None

    def step(self, frame, key, y, target):
        previous, self.last = self.last, None
        if (key not in (UP, DOWN) or type(y) is not int or type(frame) is not int
                or target is None):
            return key
        blocked, turn = 0, None
        if previous and previous[0] == frame-1 and previous[1] == target:
            _, _, old_key, old_y, missed, turn = previous
            # One sample without movement can be animation lag. Verify a
            # second failed step against world coordinates, not camera motion.
            if turn is None and old_key == key and old_y == y:
                blocked = missed + 1
                if blocked >= 2:
                    turn = DOWN if key == UP else UP
        self.last = frame, target, key, y, blocked, turn
        return turn or key
