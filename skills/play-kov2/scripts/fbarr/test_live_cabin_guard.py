"""The rear spear waits when both startup motions cross a rising blade."""
import unittest

if __package__:
    from .live_ganning import CabinReturn, cabin_guard
    from .pgm import A, B, C, DOWN, LEFT, RIGHT, UP
else:
    from live_ganning import CabinReturn, cabin_guard
    from pgm import A, B, C, DOWN, LEFT, RIGHT, UP


class CabinGuard(unittest.TestCase):
    def setUp(self):
        self.s = dict(chapter=4, phase_byte=9,
                      players={i: dict(weapon_id_hint=w, panel_closed=True, position_valid=True)
                               for i, w in ((1, "0x0262"), (2, "0x0243"))},
                      enemies=[dict(slot=1, shape=0x329BB8)])
        self.c = {i: dict(role=r, form=r, hp=hp)
                  for i, r, hp in ((28, 35, 665), (36, 5, 48), (37, 13, 55))}
        self.m = {i: dict(world_x=x, world_y=y, mode=mode, vertical_offset=0)
                  for i, x, y, mode in ((28, 851, 159, 3), (36, 771, 174, 2), (37, 722, 167, 2))}

    def cover(self, keys=(DOWN | RIGHT, UP | A), **options):
        return cabin_guard(dict(self.s, **options), self.c, self.m, keys)

    def test_spear_waits_behind_a_falling_knocked_out_ally(self):
        self.s['players'][1]['weapon_id_hint'] = '0x024C'
        self.s['enemies'][0]['shape'] = 0x329FBB
        self.c[36]['hp'] = 0
        self.m[36].update(mode=8, vertical_offset=-71)
        keys = 0, UP | A
        self.assertEqual(self.cover(keys), RIGHT | C)
        self.assertIsNone(self.cover((0, A)))
        self.assertIsNone(self.cover(keys, phase_byte=10))
        self.assertIsNone(self.cover(keys, transition=True))
        self.m[36].update(vertical_offset=0)
        self.assertIsNone(self.cover(keys))
        self.m[36].update(vertical_offset=-51)
        self.c[36]['hp'] = 1
        self.assertIsNone(self.cover(keys))
        self.c[36]['hp'] = 0
        self.m[37]['world_x'] = 976
        self.assertIsNone(self.cover(keys))
        self.m[36]['world_x'] = 950
        self.assertEqual(self.cover(keys), LEFT | C)
        self.m[36]['world_y'] = 192
        self.assertIsNone(self.cover(keys))

    def test_fire_fan_landing_with_spear_on_same_side(self):
        self.s["players"][1]["weapon_id_hint"] = "0x024C"
        self.s["enemies"] = [dict(slot=1, shape=0x33F942)]
        for slot, x, y, mode in ((28, 631, 210, 3), (36, 669, 219, 3), (37, 775, 226, 2)):
            self.m[slot].update(world_x=x, world_y=y, mode=mode)
        self.assertEqual(self.cover((A, A)), LEFT | C)
        for keys in ((A, 0), (A, UP | A), (0, A), (LEFT | A, A)):
            self.assertIsNone(self.cover(keys))
        for change in (dict(phase_byte=10), dict(enemies=[dict(slot=1, shape=0x329BB8)]),
                       dict(pause_combat=True), dict(transition=True)):
            self.assertIsNone(self.cover((A, A), **change))
        self.m[37]["world_y"] += 9
        self.assertIsNone(self.cover((A, A)))
        self.m[37]["world_y"] -= 9
        for p in self.m.values():
            p["world_x"] = 1300 - p["world_x"]
        self.assertEqual(self.cover((A, A)), RIGHT | C)
        self.m[36]["mode"] = 2
        self.assertIsNone(self.cover((A, A)))

    def test_right_hold_return_requires_open_deck_and_stops_on_enemies(self):
        self.s.update(camera={"x": 583}, enemies=[])
        self.c.pop(28)
        self.m.pop(28)
        self.m[36].update(world_x=999, world_y=176)
        self.m[37].update(world_x=999, world_y=202)
        def step(f, **changes):
            return self.back.step(f, dict(self.s, **changes), self.c, self.m)

        self.back = CabinReturn()
        self.m[36]["world_x"] = self.m[37]["world_x"] = 960
        self.assertFalse(any(step(f, camera={"x": 545}) for f in range(60)))
        self.m[36]["world_x"] = self.m[37]["world_x"] = 999
        self.back = CabinReturn()
        self.assertFalse(any(step(f) for f in range(18)))
        self.assertTrue(step(18))
        self.m[36]["world_x"] -= 164
        self.assertTrue(step(19))
        self.assertFalse(step(20, enemies=[dict(slot=2, shape=0x505452)]))
        self.assertFalse(step(21))
        self.m[36]["world_x"] += 164
        for changes in (dict(prompt="vote"), dict(exit_hint=True), dict(phase_byte=10),
                        dict(transition=True), dict(pause_combat=True), dict(camera={}),
                        dict(players={1: self.s["players"][1]})):
            self.back = CabinReturn()
            self.assertFalse(any(step(f, **changes) for f in range(40)))
        self.back = CabinReturn()
        self.c[28] = dict(role=35, hp=704)
        self.assertFalse(any(step(f) for f in range(40)))
        self.c.pop(28)
        self.m[37]["world_x"] -= 113
        self.assertFalse(any(step(f) for f in range(40, 80)))

    def test_same_side_and_mirrored_attack(self):
        self.assertEqual(self.cover(), RIGHT | C)
        self.m[36]["mode"] = 6
        self.assertEqual(self.cover((RIGHT | A, UP | A)), RIGHT | C)
        for p in self.m.values():
            p["world_x"] = 1800 - p["world_x"]
        self.assertEqual(self.cover((DOWN | LEFT, UP | A)), LEFT | C)

    def test_does_not_touch_other_routes_actions_or_inactive_bodies(self):
        for change in (dict(chapter=5), dict(phase_byte=10), dict(prompt="vote"),
                       dict(players={2: self.s["players"][2]}), dict(enemies=[]),
                       dict(enemies=[dict(slot=1, shape=0x3331DA)]), dict(position_suspended=True)):
            self.assertIsNone(self.cover(**change))
        for keys in ((DOWN | RIGHT, UP | B), (0, UP | A), (RIGHT | A, C), (LEFT | A, UP | A)):
            self.assertIsNone(self.cover(keys))
        self.s["players"][1]["weapon_id_hint"] = "0x024C"
        self.assertIsNone(self.cover())
        self.s["players"][1]["weapon_id_hint"] = "0x0262"
        self.c[37]["form"] = 26
        self.assertIsNone(self.cover())

    def test_avoid_interfering_with_a_clean_spear_launch(self):
        for slot, override in ((28, dict(mode=8)), (36, dict(vertical_offset=-2)),
                               (37, dict(mode=6)), (37, dict(world_x=960)),
                               (37, dict(world_y=199)), (37, dict(world_x=820))):
            motion = dict(self.m)
            motion[slot] = dict(motion[slot], **override)
            self.assertIsNone(cabin_guard(self.s, self.c, motion, (DOWN | RIGHT, UP | A)))
