"""Airborne warnings never supplant a known short action."""

import unittest

if __package__:
    from .arena_panel import Panel, scan, feature
    from .pgm import A, UP, DOWN
    from .close_guard import CAO_HOP
else:
    from arena_panel import Panel, scan, feature
    from pgm import A, UP, DOWN
    from close_guard import CAO_HOP


class Lane(unittest.TestCase):
    def setUp(self):
        self.p = dict(
            character_id=11,
            lives_with_current=1,
            gauge_full=5,
            position_valid=True,
            panel_closed=True,
            form_hint=None,
            weapon_id_hint="0x0243",
        )
        self.s = dict(chapter_signal=8, players={1: self.p})
        self.c = {
            j: dict(role=r, form=r, hp=hp) for j, r, hp in ((36, 13, 105), (28, 26, 390), (29, 35, 536))
        }
        self.m = {
            j: dict(world_x=x, world_y=y, vertical_offset=0, mode=2, attack_group=0)
            for j, x, y in ((36, 341, 204), (28, 138, 216), (29, 271, 210))
        }
        self.slots = (28, 29)
        self.panel = Panel(11, {})

    def snap(self):
        return scan(self.c, self.m, self.slots)

    def key(self, i):
        return self.panel.decide(i, self.s, self.c, self.m, self.slots)[0]

    def test_exact_choice_gets_priority(self):
        self.panel.choices[feature(*self.snap(), self.p)] = "连打"
        self.assertEqual(self.key(1), A)
        self.assertFalse(self.panel.unfamiliar)

    def test_pause_and_incomplete_position_cancel_a_step(self):
        self.c[28].update(role=29, form=29)
        self.m[28].update(mode=3, vertical_offset=-62)
        self.assertTrue(self.evade(1))
        self.s["pause_combat"] = True
        self.assertIsNone(self.evade(2))
        self.assertIsNone(self.panel.evasion.line)
        self.s["pause_combat"] = False
        self.p["position_valid"] = False
        self.assertIsNone(self.evade(3))

    def test_incoming_attack_from_below_reverses_the_escape(self):
        self.c[28].update(role=29, form=29)
        self.m[36]["world_y"] = 187
        self.m[28].update(mode=3, vertical_offset=-67, world_y=181)
        self.assertEqual(self.evade(1)[0], DOWN)
        self.m[28]["vertical_offset"] = 0
        self.m[28]["mode"] = 2
        self.assertIsNone(self.evade(2))

    def test_unknown_opening_watches_then_yields_to_a_known_attack(self):
        self.c[28].update(role=29, form=29)
        self.m[28].update(mode=3, vertical_offset=-62)
        self.assertEqual(self.key(0), UP)
        self.assertTrue(self.panel.unfamiliar)
        self.panel.choices[feature(*self.snap(), self.p)] = "连打"
        self.assertEqual(self.key(1), A)
        self.assertEqual(self.panel.skipped, 1)

    def evade(self, f):
        return self.panel.evasion.steer(f, self.s, self.c, *self.snap(), 11, self.slots)

    def test_vertical_escape_stops_instead_of_reversing_midair(self):
        self.c[28].update(role=29, form=29)
        self.m[28].update(mode=3, vertical_offset=-62)
        self.assertEqual(self.evade(5)[0], UP)
        self.m[36]["world_y"] = 187
        self.assertEqual(self.evade(6)[0], 0)
        self.assertIsNone(self.evade(8))

    def test_hop_needs_a_visually_identified_cao_ren(self):
        self.m[28].update(mode=3, vertical_offset=-7)
        self.assertIsNone(self.evade(1))
        self.s["enemies"] = [dict(slot=2, shape=next(iter(CAO_HOP)))]
        self.assertIsNone(self.evade(2))
        self.s["enemies"][0]["slot"] = 1
        self.assertEqual(self.evade(3)[0], UP)
        self.m[28].update(mode=2, vertical_offset=0)
        self.assertIsNone(self.evade(4))

    def test_dont_walk_into_second_swing(self):
        self.c[28].update(role=29, form=29)
        self.m[28].update(mode=3, vertical_offset=-66)
        self.m[29].update(mode=3, world_y=195)
        self.assertIsNone(self.evade(5))
