"""With no bars and little health, the fan stays outside the second spear wave."""
import unittest

if __package__:
    from .live_mountain_gate import MountainGate, _FanAdvance
    from .live_pair_board import RaftEvasion
    from .live_throw import LOTUS
    from .pgm import A, C, D, DOWN, LEFT, UP
    from .test_live_mountain_gate import foot
else:
    from live_mountain_gate import MountainGate, _FanAdvance
    from live_pair_board import RaftEvasion
    from live_throw import LOTUS
    from pgm import A, C, D, DOWN, LEFT, UP
    from test_live_mountain_gate import foot


class MountainFire(unittest.TestCase):
    def setUp(self):
        self.flow = MountainGate()
        self.flow.ice = _FanAdvance()
        self.flow.ice.used = self.flow.ice.done = True
        p = dict(lives_with_current=1, weapon_id_hint="0x024D", panel_closed=True, gauge_full=0)
        self.two = dict(p, weapon_id_hint="0x0243", inventory_slot_count=2, selected_slot=1,
                        hud_item_id=LOTUS, hud_item_count=2,
                        item_candidates=[dict(id=LOTUS, slot=1, count=2), dict(id="0x0218", slot=2, count=1)])
        self.s = dict(chapter=6, chapter_signal=6, phase_byte=0, section_signal=0, pause_combat=False,
                      players={1: p, 2: self.two}, camera=dict(x=128, y=19),
                      sprites=[(x, y, 48, 39, 4, 0, 0x5DC167) for x, y in ((172, 44), (392, 65), (275, 86))])
        self.c = {36: dict(role=5, form=5, hp=5), 37: dict(role=13, form=13, hp=43),
                  28: dict(role=53, form=53, hp=38)}
        self.m = {36: foot(409, 198), 37: foot(375, 208), 28: foot(200, 206, 3)}

    def poll(self, f, keys=(0, A), **kw):
        result = self.flow.poll(f, self.s, self.c, self.m, keys, **kw)
        return result and result[1]

    def test_dodge_only_for_the_endangered_fan(self):
        self.assertEqual(self.poll(1), (UP, A))
        self.m[36]["world_y"] = 168
        self.s["sprites"].clear()
        self.assertEqual(self.poll(2), (0, A))
        self.assertIsNone(self.poll(4))

    def test_cancel_on_new_threats_and_do_not_disturb_other_approaches(self):
        for change in ("alive", "meter", "reserve", "door", "open", "early", "wave", "air", "third", "gap"):
            self.setUp()
            if change == "alive":
                self.c[36]["hp"] = 17
            if change == "meter":
                self.two["gauge_full"] = 1
            if change == "reserve":
                self.s["players"][1]["lives_with_current"] = 2
            if change == "door":
                self.s["phase_byte"] = 4
            if change == "open":
                self.two["open_panel"] = "items"
            if change == "early":
                self.s["sprites"].pop()
            if change == "wave":
                self.assertEqual(self.poll(3), (UP, A))
                self.c[29] = dict(role=53, form=53, hp=80)
            if change == "air":
                self.m[36]["vertical_offset"] = -11
            if change == "third":
                self.c[38] = dict(hp=1)
            if change == "gap":
                self.m[37]["world_y"] = 240
            self.assertIsNone(self.poll(4), change)

    def clear_road(self):
        self.s["camera"]["x"] = 751
        self.c.pop(28)
        self.m.update({36: foot(1165, 184), 37: foot(1165, 199)})

    def incoming(self):
        self.s["camera"]["x"] = 1051
        self.m.update({36: foot(1465, 184), 37: foot(1459, 199)})
        for k, (x, y) in enumerate(((1701, 195), (1644, 195), (1647, 185), (1650, 205), (1593, 175), (1596, 215)), 28):
            role = 47 if k == 28 else 48
            self.c[k] = dict(hp=75, role=role, form=role)
            self.m[k] = foot(x, y, 1)

    def test_arm_offscreen_and_throw_once_when_the_last_spear_joins(self):
        self.clear_road()
        self.assertIsNone(self.poll(9))
        self.incoming()
        last = self.c.pop(33)
        self.assertIsNone(self.poll(10))
        self.c[33] = last
        self.assertEqual(self.poll(11), (LEFT, D))
        self.two["item_candidates"][0]["count"] = 1
        self.assertEqual(self.poll(12), (LEFT, A))
        self.assertTrue(self.flow.cover_pick.done)
        self.assertIsNone(self.poll(14))
        self.assertEqual(self.two["item_candidates"][1]["count"], 1)

    def test_never_throw_militia_in_place_of_lotus_or_select_inside_the_wave(self):
        self.clear_road()
        self.two.update(selected_slot=2, hud_item_id="0x0218", hud_item_count=1)
        self.assertIsNone(self.poll(1, busy=True))
        self.assertEqual(self.poll(2), (0, C))
        self.incoming()
        self.assertIsNone(self.poll(3))
        self.assertIsNone(self.flow.cover_pick.sent)
        self.setUp()
        self.clear_road()
        self.incoming()
        self.assertIsNone(self.poll(4))
        self.assertIsNone(self.flow.cover_pick)

    def incoming_sailors(self):
        self.s.update(phase_byte=4, section_signal=2, sprites=[])
        self.flow = RaftEvasion()
        self.c[28] = dict(role=63, form=63, hp=75)
        self.c[29] = dict(self.c[28])
        self.m.update({36: foot(884, 185), 37: foot(998, 192),
                       28: foot(740, 205, 1), 29: dict(foot(780, 227, 1), vertical_offset=-64)})

    def test_two_sailors_on_different_planes(self):
        self.incoming_sailors()
        self.assertEqual([self.poll(f) for f in range(11)],
                         [(DOWN, A)]*4 + [(UP | A, A)]*4 + [(0, A)]*3)
        self.assertIsNone(self.poll(11))
        self.incoming_sailors()
        self.assertEqual(self.poll(0), (DOWN, A))
        self.assertIsNone(self.poll(2))

    def test_only_commit_beside_a_real_second_jumper(self):
        for issue in ("meters", "reserve", "late", "not_airborne", "swapped", "close"):
            self.setUp()
            self.incoming_sailors()
            if issue == "meters":
                self.c[36]["hp"] = 26
            if issue == "reserve":
                self.s["players"][1]["lives_with_current"] = 2
            if issue == "late":
                self.m[28]["mode"] = 2
            if issue == "not_airborne":
                self.m[29]["vertical_offset"] = 0
            if issue == "swapped":
                self.c[29]["role"] = 59
            if issue == "close":
                self.m[37]["world_x"] = 903
            self.assertIsNone(self.poll(0), issue)
