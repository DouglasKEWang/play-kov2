"""Ordinary party armor pickups, exercised through the actual live pad selector."""
import unittest

if __package__:
    from .live_squad import Squad
    from .pgm import A, B, C, D, LEFT, RIGHT
    from .test_live_chain import foot, scene
    from .test_live_duo_armor import BRONZE, LIGHT, MAIL, QIN, VINE, pickup, wear
else:
    from live_squad import Squad
    from pgm import A, B, C, D, LEFT, RIGHT
    from test_live_chain import foot, scene
    from test_live_duo_armor import BRONZE, LIGHT, MAIL, QIN, VINE, pickup, wear


class SquadArmor(unittest.TestCase):
    def setUp(self):
        self.ai = Squad()
        self.f = 0
        self.s, self.c, self.m, self.p, _ = scene(5)
        self.p.update(panel_closed=True, inventory_slot_count=8)
        wear(self.p, "")
        self.c[28]["hp"] = 0
        self.s.update(chapter=2, chapter_signal=2, phase_byte=2, enemies=[], pause_combat=False,
                      drops=[pickup(LIGHT, x=170, y=160)])

    def tick(self, pads=(0,), seats=None):
        self.f += 1
        return self.ai.decide(self.f, self.s, self.c, self.m, pads, seats=seats)

    def add(self, i, role, armor="", hp=84):
        _, c, m, p, _ = scene(role, seat=i)
        p.update(panel_closed=True, inventory_slot_count=8)
        wear(p, armor)
        self.s["players"][i] = p
        self.c[35+i] = dict(c[35+i], hp=hp)
        self.m[35+i] = m[35+i]
        return p

    def test_empty_slot_after_boss_death_and_receipt_only_from_worn_coat(self):
        self.s["boss"] = dict(slot=1, name="曹仁", hp_pixels=0)
        self.assertEqual(self.tick(), (0,))
        self.assertEqual(self.tick(), (A,))
        self.assertEqual(self.ai.tactics.events[-1]["event"], "拾取按键")
        self.s["drops"] = []
        self.assertEqual(self.tick(), (0,))
        self.assertIsNone(self.ai.armor.receipt)
        wear(self.p, LIGHT)
        self.tick()
        self.assertEqual(self.ai.armor.receipt, (4, 1, "", LIGHT))
        self.assertEqual(self.ai.tactics.events[-1]["event"], "穿戴确认")

    def test_cao_ren_exit_needs_stable_offscreen_soldier_and_no_new_attack(self):
        self.s["camera"] = dict(x=1000, y=0)
        self.m[36]["world_x"] += 1000
        self.c[29], self.c[33] = dict(role=26, form=26, hp=1), dict(role=53, form=53, hp=53)
        self.m[29], self.m[33] = foot(1283, 208, 1, -200), foot(895, 176)
        for _ in range(8):
            self.assertEqual(self.tick(), (0,))
        self.m[33]["mode"] = 3
        self.assertEqual(self.tick(), (0,))
        self.m[33]["mode"] = 2
        for _ in range(9):
            self.assertEqual(self.tick(), (0,))
        self.assertEqual(self.tick(), (A,))

    def test_skip_the_refill_only_if_no_member_can_use_it(self):
        self.s["drops"].append(dict(kind="seal_refill", center_x=41, lane_y=181))
        self.p.update(inventory_slot_count=1, item_candidates=[dict(slot=1, id="0x023A", count=1)])
        self.assertEqual([self.tick(), self.tick()], [(0,), (0,)])
        self.p.update(inventory_slot_count=0, item_candidates=[])
        self.assertEqual([self.tick(), self.tick()], [(0,), (A,)])

    def test_all_four_control_slots_and_unmanaged_buttons(self):
        for i in range(1, 5):
            self.setUp()
            if i > 1:
                self.add(i, 8, BRONZE)
            pads = (B, C, LEFT, D)
            self.tick(pads, seats=(i,))
            result = list(pads)
            result[i-1] = A
            self.assertEqual(self.tick(pads, seats=(i,)), tuple(result))

    def test_only_one_receiver_then_the_weaker_partner_takes_the_shed_piece(self):
        wear(self.p, LIGHT)
        self.add(2, 13, BRONZE)
        self.add(3, 8, QIN)
        fourth = self.add(4, 1, "", hp=5)
        self.tick((0,)*4)
        self.assertEqual(self.tick((0,)*4), (0, 0, 0, A))
        wear(fourth, LIGHT)
        self.s["drops"] = [pickup(QIN, x=170, y=160)]
        self.tick((0,)*4)
        self.assertEqual(self.tick((0,)*4), (0, 0, 0, A))
        wear(fourth, QIN)
        self.s["drops"] = []
        self.assertEqual(self.tick((0,)*4), (0,)*4)
        self.s["drops"] = [pickup(LIGHT, x=184, y=160)]
        self.assertEqual(self.tick((0,)*4), (0, RIGHT, 0, 0))

    def test_keep_fire_resistance_and_replace_for_visible_fire_not_chapter_number(self):
        wear(self.p, LIGHT)
        self.s.update(xinye_fire=True, drops=[pickup(VINE, x=170, y=160)])
        self.assertEqual([self.tick(), self.tick()], [(0,), (0,)])
        self.s["xinye_fire"] = False
        self.assertEqual([self.tick(), self.tick()], [(0,), (A,)])
        self.setUp()
        wear(self.p, VINE)
        self.s.update(fire_sites=[dict(burning=True)], drops=[pickup(MAIL, x=170, y=160)])
        self.assertEqual([self.tick(), self.tick()], [(0,), (A,)])

    def test_no_downgrade_full_bag_or_ambiguous_gear(self):
        wear(self.p, QIN)
        self.assertEqual([self.tick(), self.tick()], [(0,), (0,)])
        self.p["equipment_slot_count"] = 0
        self.assertEqual([self.tick(), self.tick()], [(0,), (0,)])

    def test_release_on_attack_and_require_clearance_again(self):
        self.assertEqual(self.tick(), (0,))
        self.c[28]["hp"] = 17
        self.m[28]["mode"] = 3
        self.assertEqual(self.tick(), (0,))
        self.c[28]["hp"] = 0
        self.assertEqual(self.tick(), (0,))
        self.assertEqual(self.tick(), (A,))

    def test_no_guess_on_player_attack_airborne_or_ambiguous_plate(self):
        for target, key, value in ((self.m[36], "mode", 3), (self.m[36], "vertical_offset", -10),
                                   (self.s, "boss", {"slot": 1, "hp_pixels": 1}),
                                   (self.s, "second_boss", {"slot": 2, "hp_pixels": 0}),
                                   (self.s, "timer_hint", 2), (self.s, "chests", [dict()])):
            old = target.get(key)
            target[key] = value
            self.assertEqual([self.tick(), self.tick()], [(0,), (0,)])
            target[key] = old

    def test_keep_mission_drops_and_overlapping_targets_free(self):
        for kind, code in (("inventory", "0x023A"), ("inventory", "0x021B"),
                           ("inventory", "0x0225"), ("weapon", "0x024D"), ("seal_refill", None),
                           ("food", None), ("inventory", "0x022B"), ("equipment", VINE)):
            self.s["drops"][:] = [pickup(LIGHT, x=170, y=160),
                                 dict(kind=kind, item_id=code, center_x=175, lane_y=160)]
            self.assertEqual([self.tick(), self.tick()], [(0,), (0,)], code)

    def test_timeout_when_standing_still_and_no_pickup_during_challenge(self):
        self.s["drops"][0]["center_x"] = 270
        self.assertEqual(self.tick(), (RIGHT,))
        for _ in range(60):
            self.tick()
        self.assertEqual(self.tick(), (0,))
        self.ai = Squad(challenge=True)
        self.s["chapter_signal"] = 8
        self.assertEqual(self.tick(), (0,))


if __name__ == "__main__":
    unittest.main()
