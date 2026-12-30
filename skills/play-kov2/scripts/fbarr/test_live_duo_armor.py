"""One armor decision at a time, using simulated China 204 observations."""

import unittest

if __package__:
    from . import live_duo_armor as armor
    from .live_duo_supplies import Supplies
    from .test_live_duo import pair
else:
    import live_duo_armor as armor
    from live_duo_supplies import Supplies
    from test_live_duo import pair


def pickup(code, x=196, y=175):
    return dict(kind="equipment", item_id=code, center_x=x, lane_y=y)


def wear(p, code):
    rows = [dict(id=code, count=1, slot=1)] if code else []
    p.update(equipment_slot_count=len(rows), equipment_candidates=rows)


MAIL, LIGHT, VINE = "0x026A", "0x026B", "0x026F"
BRONZE, QIN = "0x0269", "0x026D"


class Armor(unittest.TestCase):
    def setUp(self):
        self.s, self.c, _ = pair()
        self.first, self.second = self.s["players"].values()
        for p in self.s["players"].values():
            wear(p, "")
        self.s.update(chapter=2, boss=None, enemies=[], drops=[pickup(LIGHT)])

    def choose(self, **kw):
        return armor.choose(self.s, self.c, **kw)

    def test_empty_armor_does_not_require_a_free_inventory_slot(self):
        self.first.update(inventory_slot_count=8)
        for code in armor.ROWS:
            target = pickup(code)
            self.s["drops"] = [target]
            self.assertEqual((1, target), self.choose(eligible={1}))
        self.assertEqual(len(armor.ROWS), 18)

    def test_corrupt_or_unreported_equipment_is_not_empty(self):
        self.assertEqual(armor.worn(self.first), "")
        self.assertIsNone(armor.worn({}))
        self.assertIsNone(armor.worn({"equipment_candidates": []}))
        for n, rows in [(1, []), (9, []), (False, []), (0, [{}]), (1, [None]), (1, [{}]),
                        (1, [dict(id=MAIL, count=1, slot=2)]), (1, [dict(id=MAIL, count=2, slot=1)]),
                        (1, [dict(id="0x0278", count=1, slot=1)]),
                        (1, [dict(id="0x024D", count=1, slot=1)])]:
            self.first.update(equipment_candidates=rows, equipment_slot_count=n)
            self.assertIsNone(armor.worn(self.first))
            self.assertIsNone(self.choose(eligible={1}))

    def test_cao_ren_empty_partner_first(self):
        wear(self.first, MAIL)
        self.first.update(center_x=198, lane_y=193, inventory_slot_count=8)
        self.second.update(center_x=224, lane_y=196)
        self.c[36]["hp"], self.c[37]["hp"] = 40, 11
        self.assertEqual((2, self.s["drops"][0]), self.choose())
        self.assertIsNone(self.choose(eligible=set()))
        self.assertEqual(armor.worn(self.first), MAIL)
        self.assertEqual(armor.worn(self.second), "")

    def test_old_armor_has_to_reappear_on_floor(self):
        wear(self.first, MAIL)
        self.assertEqual((1, self.s["drops"][0]), self.choose(eligible={1}))
        wear(self.first, LIGHT)
        self.s["drops"] = []
        self.assertIsNone(self.choose())
        old = pickup(MAIL, 194, 178)
        self.s["drops"] = [old]
        self.assertEqual(self.choose(), (2, old))
        wear(self.second, MAIL)
        self.assertIsNone(self.choose())

    def test_wu_palace_prioritizes_the_ten_hp_caster_then_offers_the_shed_mail(self):
        wear(self.first, MAIL)
        wear(self.second, "0x0277")
        self.c[36]["hp"], self.c[37]["hp"] = 10, 40
        higher = pickup("0x026D")
        self.s["drops"] = [higher]
        self.assertEqual(self.choose(), (1, higher))
        wear(self.first, higher["item_id"])
        self.s["drops"] = [pickup(MAIL)]
        self.assertEqual(self.choose()[0], 2)
        wear(self.second, MAIL)
        self.s["drops"] = [pickup("0x0277")]
        self.assertIsNone(self.choose())

    def test_no_churn_or_downgrade_without_clear_benefit(self):
        for current in armor.ROWS:
            wear(self.first, current)
            for code, row in armor.ROWS.items():
                self.s["drops"] = [pickup(code)]
                better = row["factor64"] < armor.ROWS[current]["factor64"]
                self.assertEqual(bool(self.choose(eligible={1})), better, (current, code))

    def test_sun_quan_compare_after_food_for_all_four_starting_outfits(self):
        # Four post-boss receipts. No title offset is passed to the policy.
        self.s.update(chapter=5, phase_byte=3)
        for p in self.s["players"].values():
            p["hp_width"] = 88
        for hp1, hp2, old1, old2, eater, owner, handoff in (
                (5, 3, LIGHT, BRONZE, 2, 1, True),
                (23, 31, BRONZE, LIGHT, 1, 2, True),
                (20, 11, MAIL, LIGHT, 2, 1, False),
                (10, 60, MAIL, LIGHT, 1, 1, False)):
            with self.subTest(hp1=hp1, hp2=hp2):
                self.c[36]["hp"], self.c[37]["hp"] = hp1, hp2
                wear(self.first, old1)
                wear(self.second, old2)
                chicken = dict(kind="food", observed_heal_pixels=40, center_x=134, lane_y=179)
                new = pickup(QIN)
                order = Supplies._choose(self.s, self.c, self.s["players"], [new, chicken])
                self.assertEqual(order[:2], (eater, chicken))
                self.c[35+eater]["hp"] += 40
                self.assertEqual(Supplies._choose(self.s, self.c, self.s["players"], [new])[:2],
                                 (owner, new))
                p = self.s["players"][owner]
                old = armor.worn(p)
                wear(p, QIN)
                self.s["drops"] = []
                self.assertIsNone(self.choose())
                self.s["drops"] = [pickup(old)]
                if handoff:
                    self.assertEqual(self.choose()[0], 3-owner)
                else:
                    self.assertIsNone(self.choose())

    def test_keep_the_only_fire_coat_and_recalculate_after_meng_you(self):
        wear(self.first, LIGHT)
        wear(self.second, BRONZE)
        self.c[36]["hp"], self.c[37]["hp"] = 5, 43
        self.s["drops"] = [pickup(QIN)]
        self.assertEqual(self.choose()[0], 1)
        self.assertEqual(self.choose(threat="火")[0], 2)
        wear(self.first, MAIL)
        wear(self.second, LIGHT)
        self.assertIsNone(self.choose(threat="火"))
        self.s.update(chapter=6, phase_byte=0, section_signal=2, drops=[pickup(VINE)])
        wear(self.first, QIN)
        self.c[36]["hp"], self.c[37]["hp"] = 58, 36
        self.assertEqual(self.choose(threat="雷")[0], 2)
        self.c[36]["hp"], self.c[37]["hp"] = 26, 57
        self.assertEqual(self.choose(threat="雷")[0], 1)
        wear(self.first, VINE)
        self.s["drops"] = [pickup(QIN)]
        self.assertEqual(self.choose(threat="雷")[0], 2)
        wear(self.second, QIN)
        self.s["drops"] = [pickup(LIGHT)]
        self.assertIsNone(self.choose(threat="雷"))

    def test_actual_attack_can_outweigh_base_factor(self):
        wear(self.first, VINE)
        self.s["boss"] = dict(name="黄盖")
        self.assertIsNone(self.choose(eligible={1}))
        self.assertEqual(self.choose(eligible={1}, threat="火")[0], 1)
        self.assertIsNone(self.choose(eligible={1}, threat="爆"))
        wear(self.first, LIGHT)
        self.s["drops"] = [pickup(VINE)]
        self.assertIsNone(self.choose(eligible={1}, threat="火"))
        self.assertEqual(self.choose(eligible={1}, threat="雷")[0], 1)
        self.assertIsNone(self.choose(eligible={1}, needs={1: {"保甲"}}))

    def test_use_combat_health_and_roles(self):
        self.first["hp_pixels"], self.second["hp_pixels"] = 1, 80
        self.assertEqual(self.choose()[0], 1)
        self.c[37]["hp"] = 11
        self.assertEqual(self.choose()[0], 2)
        self.assertEqual(self.choose(needs={1: {"前排"}})[0], 1)
        self.c[37]["hp"] = 0
        self.assertIsNone(self.choose(eligible={2}))

    def test_third_and_fourth_seats_and_jump_assignment(self):
        self.s["players"][3] = dict(self.first, character_id=1)
        self.s["players"][4] = dict(self.first, character_id=10)
        self.c[38] = dict(role=1, form=1, hp=128)
        self.c[39] = dict(role=12, form=12, hp=24)
        self.s["drops"] = [pickup("0x0276")]
        self.assertEqual(self.choose()[0], 4)
        self.assertEqual(self.choose(needs={3: {"跳跃"}})[0], 3)
        wear(self.s["players"][3], "0x0276")
        self.s["drops"] = [pickup(VINE)]
        self.assertIsNone(self.choose(eligible={3}, needs={3: {"跳跃"}}))

    def test_counter_armor_can_conflict_with_recruitment(self):
        self.s["drops"] = [pickup("0x0277")]
        self.assertEqual(self.choose(needs={1: {"收将"}})[0], 2)
        self.assertIsNone(self.choose(needs={1: {"控血"}, 2: {"刷分"}}))

    def test_do_not_chase_offscreen_or_unknown_armor(self):
        for d in (pickup(MAIL, -1), pickup(MAIL, 448), pickup(MAIL, 0, 224), pickup(MAIL, None),
                  pickup("0x0278"), pickup("0x024D"), dict(pickup(MAIL), kind="inventory")):
            self.s["drops"] = [d]
            self.assertIsNone(self.choose())
        self.s["drops"] = [pickup("0x027B"), pickup(VINE)]
        self.assertIs(self.choose()[1], self.s["drops"][1])

    def test_inactive_transformed_or_unconfirmed_player(self):
        for patch in (dict(transition="scene"), dict(prompt="dialogue"), dict(pause_combat=True)):
            self.assertIsNone(armor.choose(dict(self.s, **patch), self.c))
        for patch in (dict(position_valid=False), dict(panel_closed=False), dict(pose_hint="down"),
                      dict(lives_with_current=0), dict(form_hint="曹仁")):
            self.s["players"][1] = dict(self.first, **patch)
            self.assertIsNone(self.choose(eligible={1}))
        self.s["players"][1] = self.first
        self.c[36].update(form=26)
        self.assertIsNone(self.choose(eligible={1}))
