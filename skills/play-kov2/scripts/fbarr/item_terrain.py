"""Read-only water cues for China 204. No keys, frame stepping or item selection."""
from collections import deque


RIPPLES = frozenset((0x60DC4E, 0x60DCC9, 0x60DD33))
AFFECTED = ("0x022B", "0x022C")  # 火焰弹、烟雾弹
WINDOW = 12


def _centers(sprites):
    for record in sprites:
        if not isinstance(record, (list, tuple)) or len(record) < 7:
            continue
        x, y, width, height, _, _, shape = record[:7]
        if (type(shape) is int and shape in RIPPLES
                and all(type(v) is int for v in (x, y, width, height))
                and width > 0 and height > 0):
            yield x + width / 2, y + height / 2


class RippleWindow:
    """Call once per observed frame. Use a fresh instance on a new game or load.

    A ripple near the feet warrants avoiding fire and smoke. A missed cue never
    proves dry ground, especially in the air, at a bank or in an untested scene.
    """

    def __init__(self):
        self._scene = self._frame = None
        self._tracks = {}

    def observe(self, frame, state, combat, motion):
        scene = tuple(state.get(k) for k in ("chapter_signal", "phase_byte", "section_signal"))
        if self._frame != frame - 1 or scene != self._scene:
            self._tracks.clear()
        self._frame, self._scene = frame, scene
        camera = state.get("camera") or {}
        sprites = state.get("sprites")
        if (state.get("transition") or state.get("position_suspended") or state.get("prompt")
                or not isinstance(sprites, (list, tuple))
                or any(type(camera.get(k)) is not int for k in ("x", "y"))):
            self._tracks.clear()
            return {}
        centers = tuple(_centers(sprites))
        result = {}
        for seat in range(1, 5):
            slot = seat + 35
            actor = combat.get(slot) or {}
            foot = motion.get(slot) or {}
            if (type(actor.get("hp")) is not int or actor["hp"] <= 0 or type(actor.get("role")) is not int
                    or any(type(foot.get(k)) is not int for k in ("world_x", "world_y"))):
                self._tracks.pop(seat, None)
                continue
            identity = actor["role"], actor.get("form")
            old, hits = self._tracks.get(seat, (None, None))
            if identity != old:
                hits = deque(maxlen=WINDOW)
                self._tracks[seat] = identity, hits
            x = foot["world_x"] - camera["x"]
            y = foot["world_y"] - camera["y"]
            hits.append(any(abs(cx - x) <= 12 and abs(cy - y) <= 12 for cx, cy in centers))
            count = sum(hits)
            result[seat] = {
                "terrain": "water_cue" if count >= 2 else "unknown",
                "ripple_frames": count,
                "observed_frames": len(hits),
                "avoid": list(AFFECTED) if count >= 2 else [],
            }
        return result
