"""Single-seat and team guards for the already-selected iron lotus."""
import unittest
from unittest.mock import patch
if __package__:
    from . import live_deity as spells
    from .pgm import UP, DOWN, D
else:
    import live_deity as spells
    from pgm import UP, DOWN, D


def encounter(seat=1):
    target = dict(slot=1, is_boss=True, shape=0x394706)
    p = dict(character_id=7, hp_pixels=78, gauge_full=1, lives_with_current=2,
             position_valid=True, panel_closed=True, weapon_id_hint="0x0253",
             inventory_slot_count=1, selected_slot=1, hud_item_count=5,
             hud_item_id="0x022D", item_candidates=[dict(slot=1, id="0x022D", count=5)])
    s = dict(chapter_signal=5, phase_byte=0, section_signal=2, pause_combat=False,
             players={seat: p}, boss=dict(name="徐晃", slot=1), enemies=[target])
    c = {35+seat: dict(role=8, form=8, hp=78), 28: dict(role=39, form=39, hp=480)}
    m = {35+seat: dict(world_x=2013, world_y=161, mode=2, vertical_offset=0),
         28: dict(world_x=1916, world_y=162, mode=3, vertical_offset=0)}
    return target, p, s, c, m


class PreparedLotus(unittest.TestCase):
    def setUp(self):
        face = patch.object(spells.reactions, "face_left", return_value=True)
        face.start()
        self.addCleanup(face.stop)
        self.reset()

    def reset(self, i=1):
        self.i = i
        self.target, self.p, self.s, self.c, self.m = encounter(i)
        self.hero, self.foe = self.m[35+i], self.m[28]
        self.caster = spells.Summons()

    def start(self, **kw):
        return self.caster.start(0, self.s, self.c, self.m, self.i, self.target, **kw)

    def step(self, f):
        x = self.caster.tick(f, self.s, self.c, self.m, {self.i})
        if x:
            self.assertEqual(x[0], self.i)
            return x[1][0]

    def overlay(self):
        self.assertEqual(self.start()[0], UP)
        for f in range(1, 7):
            self.assertIsNotNone(self.step(f))
        self.p.update(gauge_full=self.p["gauge_full"]-1, position_valid=False)
        self.s.update(pause_combat=True, position_suspended=True)
        self.s["boss"]["slot"] = None
        self.hero.update(world_y=158)
        self.foe.update(world_x=1940, mode=2)
        for f in range(7, 74):
            self.assertEqual(self.step(f), 0)

    def spent(self):
        self.overlay()
        self.assertEqual([self.step(f) for f in range(74, 77)], [D, D, D])
        for f in range(77, 88):
            self.assertEqual(self.step(f), 0)
        self.p["item_candidates"][0]["count"] = self.p["hud_item_count"] = 4
        for f in range(88, 140):
            self.assertEqual(self.step(f), 0)

    def release(self):
        self.spent()
        self.s.update(pause_combat=False, position_suspended=False)
        self.p["position_valid"] = True
        self.c[28]["hp"] = 332
        self.foe.update(mode=8, vertical_offset=-13)
        self.s["boss"]["slot"] = 1
        self.assertEqual([self.step(f) for f in range(140, 143)], [0, 0, 0])
        self.assertEqual(self.step(143), DOWN)
        for f in range(144, 151):
            self.assertIsNotNone(self.step(f))

    def test_allow_the_last_bar_only_when_the_solo_counter_is_explicitly_safe(self):
        self.assertIsNone(self.start(reserve=1))
        self.s["players"][2] = {}
        self.assertIsNone(self.start())
        self.s["players"].pop(2)
        self.c[37] = dict(hp=10)
        self.assertIsNone(self.start())
        self.c[37]["hp"] = 0
        self.assertEqual(self.start()[0], UP)

    def test_all_seats_confirm_their_own_selected_stack(self):
        for i in range(1, 5):
            with self.subTest(i=i):
                self.reset(i)
                self.s["players"][i % 4 + 1] = {}
                self.assertIsNone(self.start())
                self.p["gauge_full"] = 2
                self.spent()

    def test_no_wheel_or_unconfirmed_cast(self):
        for field, value in (("hud_item_count", 4), ("selected_slot", 2),
                             ("hud_item_id", "0x0226"), ("panel_closed", False),
                             ("weapon_id_hint", "0x0252"), ("open_panel", "items"),
                             ("character_id", 16), ("inventory_slot_count", 2)):
            self.reset()
            self.p[field] = value
            with self.subTest(field=field):
                self.assertIsNone(self.start())

    def test_match_charge_animation_lane_and_age(self):
        for field, value in (("world_x", 1904), ("world_x", 1923), ("world_y", 166),
                             ("world_y", 155), ("mode", 2), ("vertical_offset", -12)):
            self.reset()
            self.foe[field] = value
            with self.subTest(field=field, value=value):
                self.assertIsNone(self.start())
        self.reset()
        self.target["shape"] = 0x3942B2
        self.assertIsNone(self.start())

    def test_overlay_does_not_authorize_an_unrelated_throw(self):
        for hazard in ("officer", "form", "seat", "marker", "moved", "threat", "unpaid",
                       "item", "lost", "jump", "missing", "double", "pose"):
            self.reset()
            self.overlay()
            if hazard == "officer":
                self.c[28]["role"] = 30
            if hazard == "form":
                self.c[28]["form"] = 42
            if hazard == "seat":
                self.s["boss"]["slot"] = 2
            if hazard == "marker":
                self.s["position_suspended"] = False
            if hazard == "moved":
                self.foe["world_y"] += 8
            if hazard == "threat":
                self.foe["mode"] = 3
            if hazard == "unpaid":
                self.p["gauge_full"] = 1
            if hazard == "item":
                self.p["hud_item_id"] = "0x0226"
            if hazard == "lost":
                self.p["item_candidates"][0]["count"] = 4
            if hazard == "jump":
                self.foe["vertical_offset"] = -1
            if hazard == "missing":
                self.p["selected_slot"] = None
            if hazard == "double":
                self.s["second_boss"] = dict(name="曹操")
            if hazard == "pose":
                self.p["pose_hint"] = "down"
            with self.subTest(hazard=hazard):
                self.assertIsNone(self.step(74))
                self.assertIsNone(self.step(75))

    def test_unconfirmed_consumption_never_retries_D(self):
        self.overlay()
        self.assertEqual([self.step(f) for f in range(74, 77)], [D, D, D])
        for f in range(77, 97):
            self.assertEqual(self.step(f), 0)
        self.assertIsNone(self.step(97))

    def test_no_second_spike_without_damage_or_descent(self):
        self.release()
        self.foe.update(world_x=1872, vertical_offset=-114)
        self.assertEqual(self.step(151), 0)
        self.foe["vertical_offset"] = -113
        self.assertEqual(self.step(152), 0)
        self.c[28]["hp"] = 305
        self.foe["vertical_offset"] = -115
        self.assertEqual(self.step(153), 0)
        self.foe["vertical_offset"] = -114
        self.assertEqual(self.step(154), DOWN)
        for f in range(155, 162):
            self.assertIsNotNone(self.step(f))
        self.assertIsNone(self.step(162))


if __name__ == "__main__":
    unittest.main()
