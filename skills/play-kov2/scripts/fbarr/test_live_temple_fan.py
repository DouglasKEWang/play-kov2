"""Synthetic state tests. No emulator or snapshot needed."""
import unittest

if __package__:
    from .live_temple_fan import A, B, C, DOWN, LEFT, RIGHT, TempleFan
else:
    from live_temple_fan import A, B, C, DOWN, LEFT, RIGHT, TempleFan


def body(x, y=238, mode=2, height=0):
    return dict(world_x=x, world_y=y, mode=mode, vertical_offset=height)


class TempleFanTests(unittest.TestCase):
    def setUp(self):
        self.ctrl = TempleFan()
        self.p = dict(character_id=5, lives_with_current=1, weapon_id_hint="0x024C", gauge_full=1)
        self.s = dict(chapter=6, chapter_signal=6, phase_byte=2, section_signal=4,
                      camera=dict(x=0, y=0), players={1: self.p})
        self.c = {36: dict(role=5, form=5, hp=82)}
        self.m = {36: body(180)}

    def enemy(self, slot, role, x, y=238, mode=2, height=0):
        self.c[slot] = dict(role=role, form=role, hp=40)
        self.m[slot] = body(x, y, mode, height)

    def key(self, frame):
        return self.ctrl.poll(frame, self.s, self.c, self.m)[0]

    def test_passes_back_when_not_solo_or_not_safe(self):
        for patch in [dict(players={1: self.p, 2: self.p}), dict(phase_byte=0), dict(section_signal=5),
                      dict(boss={"name": "左慈"}), dict(pause_combat=True), dict(prompt=3),
                      dict(position_suspended=True), dict(transition=True), dict(chapter=5)]:
            self.assertIsNone(self.ctrl.poll(1, dict(self.s, **patch), self.c, self.m))
        self.assertIsNone(self.ctrl.poll(2, self.s, self.c, self.m, busy=True))
        self.c[38] = dict(hp=1)
        self.assertIsNone(self.ctrl.poll(2, self.s, self.c, self.m))
        self.c.pop(38)
        self.p["weapon_id_hint"] = "0x024D"
        self.assertIsNone(self.ctrl.poll(2, self.s, self.c, self.m))

    def test_enemy_scope_overrides_short_hold(self):
        self.enemy(28, 59, 1050, mode=8)
        self.assertEqual(self.key(9), RIGHT)
        self.enemy(28, 59, 260, mode=8)
        self.assertIsNone(self.ctrl.poll(10, self.s, self.c, self.m))
        self.enemy(28, 72, 131)
        self.assertEqual(self.key(11), LEFT | A)
        self.enemy(29, 44, 460, mode=1, height=-140)
        self.assertIsNone(self.ctrl.poll(12, self.s, self.c, self.m))

    def test_no_item_detour_or_attacking_high_snake(self):
        self.s["drops"] = [{"item_id": "0x021E", "world_x": 120, "world_y": 230}]
        self.enemy(28, 71, 107, height=-110)
        self.assertEqual(self.key(300), RIGHT)
        self.m[28]["vertical_offset"] = 0
        self.assertEqual(self.key(305), LEFT | A)

    def test_turn_only_when_all_snakes_are_high_behind_and_gauge_is_spare(self):
        self.p["gauge_full"] = 2
        self.enemy(29, 72, 102, mode=1, height=-160)
        self.assertEqual(self.key(138), LEFT | DOWN)
        self.p["gauge_full"] = 1
        self.assertEqual(self.key(155), RIGHT)
        self.p["gauge_full"] = 2
        self.enemy(28, 72, 305, mode=1, height=-108)
        self.assertEqual(self.key(161), RIGHT)

    def test_bolt_is_only_relevant_near_the_current_lane(self):
        self.m[36] = body(180, 191)
        self.s["sprites"] = [(265, -57, 48, 243, 4, 0, 0x5D8A9A)]
        self.assertEqual(self.key(60), DOWN)
        self.s["sprites"] = []
        for t in range(61, 76):
            self.assertEqual(self.key(t), DOWN)
        self.m[36]["world_y"] = 233
        self.assertEqual(self.key(76), RIGHT | DOWN)

    def test_inactive_bolt_expires_and_ignores_other_palettes(self):
        self.m[36] = body(180, 191)
        self.s["sprites"] = [(265, -57, 48, 243, 5, 0, 0x5D8A9A)]
        self.assertEqual(self.key(10), RIGHT | DOWN)
        self.s["sprites"] = [(265, -57, 48, 243, 4, 0, 0x5D8A9A)]
        self.assertEqual(self.key(16), DOWN)
        self.s["sprites"] = []
        for t in range(17, 36):
            self.key(t)
        self.assertEqual(self.key(36), RIGHT | DOWN)

    def test_bolt_never_changes_the_route_after_barrels_or_farther_inside(self):
        self.m[36] = body(180, 191)
        self.s["sprites"] = [(265, -57, 48, 243, 4, 0, 0x5D8A9A)]
        self.enemy(28, 65, 230, y=190)
        self.assertEqual(self.key(25), RIGHT | A)
        del self.c[28]
        for t in range(26, 34):
            self.key(t)
        self.assertEqual(self.key(34), RIGHT | DOWN)
        self.ctrl = TempleFan()
        self.s["camera"]["x"] = 340
        self.m[36] = body(520, 191)
        self.assertEqual(self.key(80), RIGHT | DOWN)

    def test_keep_last_gauge_while_other_barrel_sleeps(self):
        self.enemy(28, 65, 330, mode=3)
        self.enemy(29, 65, 420, mode=0)
        self.assertEqual(self.key(3), RIGHT | C)
        self.p["gauge_full"] = 2
        self.assertEqual(self.key(10), LEFT)
        self.assertEqual([self.key(t) for t in range(11, 18)], [LEFT] * 3 + [RIGHT | B] * 4)

    def test_wait_until_drop_animation_ends(self):
        self.enemy(28, 65, 55, mode=1, height=-80)
        self.enemy(29, 65, 126, mode=1, height=-31)
        self.assertEqual(self.key(47), 0)
        self.assertEqual(self.key(48), 0)
        self.m[29].update(mode=3, vertical_offset=0)
        self.assertEqual([self.key(t) for t in range(49, 57)], [RIGHT] * 4 + [LEFT | B] * 4)
        self.assertNotEqual(self.key(60), LEFT | B)

    def test_spike_phase_needs_same_lane_and_consecutive_samples(self):
        self.s["sprites"] = [(196, 113, 16, 112, 20, 0, 0x79EF1C),
                             (205, 126, 16, 112, 20, 0, 0x79EF1C)]
        self.assertEqual(self.key(100), 0)
        self.s["sprites"][1] = (205, 128, 16, 110, 20, 0, 0x79EF90)
        self.assertEqual(self.key(102), 0)
        self.s["sprites"][1] = (205, 126, 16, 112, 20, 0, 0x79EF1C)
        self.assertEqual(self.key(103), 0)
        self.s["sprites"][1] = (205, 128, 16, 110, 20, 0, 0x79EF90)
        self.assertEqual(self.key(104), RIGHT | B)


if __name__ == "__main__":
    unittest.main()
