"""Verify the water offer, shoulder confirmation and the gun handoff."""
import unittest
from types import SimpleNamespace

if __package__:
    from .agent_game import VECTOR
    from .live_duo import Controller
    from .live_rebound import Rebound
    from .live_select import Select
    from .live_zhang_halberd import Rematch, HALBERD, SPEAR, WATER
    from .pgm import A, B, C, D, UP, DOWN, LEFT, RIGHT
    from .test_live_duo import pair, stack
else:
    from agent_game import VECTOR
    from live_duo import Controller
    from live_rebound import Rebound
    from live_select import Select
    from live_zhang_halberd import Rematch, HALBERD, SPEAR, WATER
    from pgm import A, B, C, D, UP, DOWN, LEFT, RIGHT
    from test_live_duo import pair, stack


def surrender():
    s, c, m = pair()
    s.update(chapter=3, chapter_signal=3, phase_byte=1, section_signal=5, prompt="dialogue",
             camera=dict(x=1345, y=16), boss=dict(name="张郃", slot=1, hp_pixels=0, pose_hint="down"))
    c[28] = dict(role=32, form=32, hp=1)
    for i, x in ((28, 1700), (36, 1610), (37, 1615)):
        m[i].update(world_x=x, world_y=189, mode=1 if i == 28 else 2, vertical_offset=0)
    for i, weapon in ((1, "0x024C"), (2, SPEAR)):
        p = s["players"][i]
        p.update(gauge_full=2, weapon_id_hint=weapon, sprite_index=0)
        stack(p, WATER)
    return s, c, m


class Selection(unittest.TestCase):
    def test_wheel_closes_and_confirms_the_hud_before_use(self):
        s, _, m = surrender()
        p = s["players"][1]
        s["prompt"] = None
        p.update(hud_item_id=None, selected_slot=None)
        wheel = Select(1, WATER, 1)
        self.assertEqual(wheel.poll(0, s, m), C)
        direction = next(k for k, v in VECTOR.items() if v)
        p.update(panel_closed=False, open_panel="items",
                 panel_slots=[dict(p["item_candidates"][0], direction=direction)])
        for f in range(1, 23):
            if f == 20:
                p["selected_slot"] = 1
            self.assertEqual(wheel.poll(f, s, m), VECTOR[direction] if 13 <= f < 20 else C if f == 22 else 0)
        self.assertFalse(wheel.ready)
        p.update(panel_closed=True, open_panel=None, hud_item_id=WATER)
        for f in range(23, 33):
            self.assertFalse(wheel.poll(f, s, m))
        self.assertTrue(wheel.ready)
        self.assertFalse(wheel.failed)

    def test_missing_frame_or_changed_count_closes_once(self):
        for changed in (False, True):
            s, _, m = surrender()
            s["prompt"] = None
            p = s["players"][1]
            p["hud_item_id"] = None
            wheel = Select(1, WATER, 1)
            self.assertEqual(wheel.poll(40, s, m), C)
            p.update(open_panel="items", panel_closed=False)
            if changed:
                p["item_candidates"][0]["count"] = 2
            self.assertEqual(wheel.poll(41 if changed else 44, s, m), C)
            self.assertIsNone(wheel.poll(45, s, m))
            self.assertTrue(wheel.failed)
            self.assertFalse(wheel.ready)


class OptionalBranch(unittest.TestCase):
    def test_preserve_water_by_default(self):
        self.assertFalse(Controller().halberd)
        self.assertTrue(Controller(halberd=True).tactics.last_spear)
        for option in (dict(recruit_zhang_he=True), dict(side="wei")):
            with self.assertRaises(ValueError):
                Controller(halberd=True, **option)

    def test_requires_space_a_single_bottle_and_two_seats(self):
        for bad in ("two", "full", "missing", "form", "meter", "wrong_weapon"):
            s, c, m = surrender()
            p, q = s["players"].values()
            if bad == "two":
                stack(p, WATER, 2)
            if bad == "full":
                q.update(inventory_slot_count=8, item_candidates=[
                    dict(slot=n, id=hex(0x220 + n), count=1) for n in range(1, 9)])
            if bad == "missing":
                del s["players"][2]
            if bad == "form":
                q["form_hint"] = 29
            if bad == "meter":
                p["gauge_full"] = 0
            if bad == "wrong_weapon":
                q["weapon_id_hint"] = HALBERD
            fight = Rematch()
            self.assertIsNone(fight.poll(0, s, c, m), bad)
            self.assertFalse(fight.paid)

    def test_single_offer_requires_inventory_debit_and_boss_recovery(self):
        s, c, m = surrender()
        r = Rematch()
        self.assertEqual(r.poll(0, s, c, m)[0], (0, 0))
        s["prompt"] = None
        self.assertEqual(r.poll(105, s, c, m)[0], (B | C, 0))
        self.assertFalse(r.paid)
        for f in range(106, 110):
            self.assertEqual(r.poll(f, s, c, m)[0], (0, 0))
        s["players"][1]["inventory_slot_count"] = 0
        r.poll(110, s, c, m)
        self.assertFalse(r.paid, "a partial inventory is not a debit")
        s["players"][1]["item_candidates"] = []
        r.poll(111, s, c, m)
        self.assertTrue(r.paid)
        self.assertFalse(r.recovered)
        c[28]["hp"] = 234
        r.poll(112, s, c, m)
        self.assertTrue(r.recovered)
        self.assertEqual(r.stage, "charge")

    def test_revalidate_the_partner_when_the_dialogue_closes(self):
        for change in (dict(weapon_id_hint=HALBERD), dict(open_panel="items"), dict(gauge_full=0),
                       dict(form_hint=32), dict(inventory_slot_count=8), dict(character_id=2)):
            s, c, m = surrender()
            r = Rematch()
            r.poll(0, s, c, m)
            s["prompt"] = None
            s["players"][2].update(change)
            self.assertIsNone(r.poll(105, s, c, m), change)
            self.assertEqual(r.stage, "done")
            self.assertFalse(r.paid)

    def test_loss_of_throw_lane_closes_the_wheel(self):
        s, c, m = surrender()
        r = Rematch()
        r.poll(0, s, c, m)
        s["prompt"] = None
        p = s["players"][1]
        p["hud_item_id"] = None
        self.assertEqual(r.poll(105, s, c, m)[0], (C, 0))
        p.update(open_panel="items", panel_closed=False)
        m[36]["world_y"] += 18
        self.assertEqual(r.poll(106, s, c, m)[0], (C, 0))
        self.assertIsNone(r.poll(107, s, c, m))
        self.assertFalse(r.paid)

    def test_wall_intercept_and_pickup_receipt(self):
        s, c, m = surrender()
        s["prompt"] = None
        r = Rematch()
        r.stage, r.first, r.start = "charge", 0, 125
        r.hits, r.dash, r.side = 2, 130, RIGHT
        m[36].update(world_x=1760, world_y=183)
        m[28].update(world_x=1838, mode=3)
        c[28]["hp"] = 214
        self.assertEqual(r.poll(143, s, c, m)[0], (RIGHT, DOWN))
        self.assertEqual(r.poll(144, s, c, m)[0], (RIGHT | A, DOWN))
        m[28]["mode"] = 8
        s["drops"] = [dict(possible_ids=["0x023F", HALBERD], center_x=420, lane_y=174)]
        r.poll(152, s, c, m)
        self.assertEqual(r.hits, 2)
        c[28]["hp"] = 204
        r.poll(153, s, c, m)
        r.poll(162, s, c, m)
        self.assertEqual(r.stage, "scoop")
        self.assertEqual(r.hits, 3)
        self.assertFalse(r.got)
        stack(s["players"][2], "0x023F")
        r.poll(163, s, c, m)
        self.assertFalse(r.got)
        stack(s["players"][2], HALBERD)
        r.poll(165, s, c, m)
        self.assertTrue(r.got)
        self.assertEqual(r.poll(166, s, c, m)[0], (DOWN, DOWN))

    def test_no_phoenix_without_real_damage_and_displacement(self):
        s, c, m = surrender()
        s["prompt"] = None
        c[28]["hp"] = 342
        m[28].update(mode=12, vertical_offset=-20)
        m[36]["world_x"], m[37]["world_x"] = 1756, 1650
        s["effects"] = {"bagua": {"stone_ticks": 153}}
        relay = SimpleNamespace(name="张郃", paid=True, connected=True)
        r = Rebound()
        r.poll(0, s, c, m, relay=relay)
        self.assertEqual(r.phase, "line")
        m[36]["world_x"] = 1640
        for f in range(1, 13):
            cmd, _ = r.poll(f, s, c, m)
            self.assertFalse(cmd[1] & (B | D))
        self.assertEqual(cmd[0], A)
        m[28].update(mode=8, vertical_offset=-63, world_x=1731)
        for f in range(13, 34):
            r.poll(f, s, c, m)
            self.assertIsNone(r.launch)
        c[28]["hp"] = 321
        for f in range(34, 53):
            r.poll(f, s, c, m)
        self.assertEqual(r.launch, 52)
        for f in range(53, 57):
            cmd, _ = r.poll(f, s, c, m)
        self.assertEqual(cmd[1], UP | B)

    def test_wall_wakeup_waits_for_a_new_float_before_using_book(self):
        s, c, m = surrender()
        s.update(chapter=5, prompt=None, boss={"name": "孙权"})
        q = s["players"][2]
        stack(q, "0x0225", 1)
        m[36].update(world_x=1823, world_y=224)
        m[37].update(world_x=1804, world_y=234)
        m[28].update(world_x=1871, world_y=247, mode=8)
        c[28].update(role=9, form=9, hp=591)
        c[29] = dict(role=69, hp=112)
        sun = SimpleNamespace(strike=400, paid=True)
        sequence = Rebound()
        self.assertEqual(sequence.poll(510, s, c, m, sun=sun)[0], (0, 0))
        m[28]["mode"] = 3
        for f in range(511, 520):
            cmd, _ = sequence.poll(f, s, c, m, sun=sun)
            self.assertFalse(cmd[1] & D)
        m[28]["mode"] = 12
        self.assertEqual(sequence.poll(520, s, c, m, sun=sun)[0], (0, D))
        self.assertFalse(sequence.paid)
        self.assertFalse(sequence.poll(521, s, c, m, sun=sun)[0][1] & D)
        q.update(inventory_slot_count=0, item_candidates=[])
        sequence.poll(522, s, c, m, sun=sun)
        self.assertTrue(sequence.paid)


if __name__ == "__main__":
    unittest.main()
