"""Direction choices for two hidden characters. No emulator or game files needed."""
import unittest

if __package__:
    from . import live_chain, live_moves
    from .pgm import A, B, DOWN, LEFT, RIGHT
    from .test_live_chain import scene
else:
    import live_chain
    import live_moves
    from pgm import A, B, DOWN, LEFT, RIGHT
    from test_live_chain import scene


class HiddenDirections(unittest.TestCase):
    def start(self, role, seat=1, facing=RIGHT, gap=56):
        self.seat = seat
        self.s, self.c, self.m, actor, self.e = scene(role, seat, -gap if facing == LEFT else gap, 59)
        actor["weapon_id_hint"] = None
        self.s["sprites"][0][5] = int(facing == LEFT)
        self.actor = self.m[35 + seat]
        self.agent = live_chain.Chains()
        self.frame = -1

    def tick(self, veto=False):
        self.frame += 1
        self.agent.begin(self.frame, self.s)
        pad, _ = self.agent.engage(self.s, self.c, self.m, self.seat, self.e)
        pads = [0] * 4
        pads[self.seat-1] = 0 if veto else pad
        self.agent.finish(pads)
        return pads[self.seat-1]

    def test_confirmed_swings_then_one_motion(self):
        for role, taps in ((19, 3), (20, 4)):
            for seat in range(1, 5):
                for side in (LEFT, RIGHT):
                    with self.subTest(role=role, seat=seat, side=side):
                        self.start(role, seat, side)
                        self.assertEqual(self.tick(), A)
                        self.actor["mode"] = 3
                        for hit in range(taps):
                            for _ in range(8):
                                self.tick()
                            self.c[28]["hp"] -= 8
                            self.m[28]["mode"] = 8
                            self.tick()
                            self.assertEqual(self.agent.events[-1]["event"], "命中")
                            self.assertEqual([self.tick(), self.tick()], [0, 0])
                            if hit + 1 < taps:
                                self.assertEqual(self.tick(), A)
                        expected = ([side | A] * 3 if role == 19 else
                                    [DOWN] * 3 + [DOWN | side] * 3 + [side | A] * 3)
                        self.assertEqual([self.tick() for _ in expected], expected)
                        self.assertEqual(self.tick(), 0)

    def test_no_finisher_from_hit_counter_or_ally_damage(self):
        for role in (19, 20):
            self.start(role)
            self.assertEqual(self.tick(), A)
            self.actor["mode"] = 3
            self.s["hit_labels"] = [{"value": 8}]
            for _ in range(10):
                self.tick()
            self.assertEqual(self.agent.active[1].hits, 0)
            self.c[37] = dict(hp=49)
            self.m[37] = {**self.actor, "mode": 6}
            self.c[28]["hp"] -= 9
            self.m[28]["mode"] = 8
            self.assertEqual(self.tick(), 0)
            self.assertNotIn(1, self.agent.active)

    def test_no_long_distance_input_and_guard_can_interrupt(self):
        for role, limit, expected in ((19, 94, RIGHT | A), (20, 111, DOWN)):
            self.start(role, gap=limit + 1)
            self.assertEqual(self.tick(), RIGHT)
            self.assertFalse(self.agent.active)
            self.start(role, gap=limit)
            self.assertEqual(self.tick(), expected)
            self.assertEqual(self.tick(veto=True), 0)
            self.assertFalse(self.agent.active)

    def test_metered_moves_remain_separate(self):
        for role, expected in ((19, "236B"), (20, "46B")):
            style = live_moves.STYLES[role]
            self.assertEqual(style.boss, expected)
            self.assertFalse(any((live_moves.motion_key(style.finish, LEFT, t) or 0) & B
                                 for t in range(10)))
