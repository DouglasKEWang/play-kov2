"""The two palace ambushes have different lanes and meter requirements."""
from types import SimpleNamespace
import unittest

if __package__:
    from .live_casts import attempts
    from .live_palace_approach import PalaceApproach
    from .test_live_duo_weapons import game
    from .pgm import LEFT, UP, DOWN, B, D
else:
    from live_casts import attempts
    from live_palace_approach import PalaceApproach
    from test_live_duo_weapons import game
    from pgm import LEFT, UP, DOWN, B, D


def wave(air=False):
    s, c, m = game(chapter=5, phase=3)
    s.update(section_signal=5)
    s["players"][1]["weapon_id_hint"] = "0x024D"
    s["players"][2]["gauge_full"] = 4 if air else 5
    m[36]["world_x"] = 1433 if air else 991
    m[37]["world_x"] = 1503 if air else 993
    group = ((53, 1498, -99), (53, 1570, -98), (53, 1636, -30)) if air else (
        (59, 1058, 0), (58, 1124, 0))
    for k, (role, x, z) in enumerate(group, 28):
        c[k] = dict(role=role, hp=55)
        m[k] = dict(mode=1, world_x=x, world_y=186, vertical_offset=z)
    return s, c, m


def final_charge():
    s, c, m = game(chapter=5, phase=3)
    s.update(section_signal=6, boss=dict(name="孙权"), effects={})
    c[28] = dict(role=9, form=9, hp=161)
    m[28] = dict(world_x=1164, world_y=247, mode=8, vertical_offset=0)
    m[36].update(world_x=1226, world_y=247)
    m[37].update(world_x=1389, world_y=247)
    c[36]["hp"], c[37]["hp"] = 5, 3
    s["players"][1].update(weapon_id_hint="0x024D", gauge_full=0)
    s["players"][2].update(gauge_full=0, inventory_slot_count=1,
                           item_candidates=[dict(id="0x0212", slot=1, count=1)],
                           selected_slot=1, hud_item_id="0x0212", hud_item_count=1)
    return s, c, m


class DragonRefill(unittest.TestCase):
    def test_wait_until_the_formation_ends_and_only_press_once(self):
        s, c, m = final_charge()
        nav = PalaceApproach()
        s["effects"]["shared_status_ticks"] = 1
        self.assertIsNone(nav.poll(1, s, c, m))
        self.assertIsNone(nav.dragon)
        s["effects"].clear()
        self.assertEqual(nav.poll(2, s, c, m)[0], (UP, D))
        self.assertEqual(nav.poll(3, s, c, m)[0], (UP, 0))
        s["players"][2].update(item_candidates=[], inventory_slot_count=0)
        self.assertEqual(nav.poll(4, s, c, m)[0], (UP, 0))
        self.assertIsNone(nav.poll(5, s, c, m))

    def test_only_when_both_are_exhausted_and_sun_is_grounded_far_enough_away(self):
        for issue in ("rise", "air", "close", "high", "meter", "life", "healthy", "empty", "pair"):
            s, c, m = final_charge()
            if issue == "rise":
                m[28]["mode"] = 2
            if issue == "air":
                m[28]["vertical_offset"] = -12
            if issue == "close":
                m[37]["world_x"] = 1350
            if issue == "high":
                c[28]["hp"] = 181
            if issue == "meter":
                s["players"][2]["gauge_full"] = 1
            if issue == "life":
                s["players"][1]["lives_with_current"] = 2
            if issue == "healthy":
                c[37]["hp"] = 43
            if issue == "empty":
                s["players"][2].update(item_candidates=[], inventory_slot_count=0)
            if issue == "pair":
                s["second_boss"] = {"name": "周泰"}
            self.assertIsNone(PalaceApproach().poll(1, s, c, m), issue)


class Ambush(unittest.TestCase):
    def test_last_charge_defends_a_wounded_swordsman_only_against_the_lower_group(self):
        s, c, m = wave()
        s.update(section_signal=3)
        p, q = s["players"].values()
        p.update(weapon_id_hint="0x0262")
        q.update(gauge_full=1)
        m[36].update(world_x=304, world_y=179)
        m[37].update(world_x=293, world_y=185)
        m[28].update(world_x=432, world_y=215)
        m[29].update(world_x=504, world_y=217)
        self.assertIsNone(PalaceApproach().poll(1, s, c, m))
        c[36].update(hp=5)
        nav = PalaceApproach()
        self.assertEqual(nav.poll(1, s, c, m)[0], (UP, UP))
        self.assertEqual(nav.casting[2], (1, 2))
        self.assertIsNone(nav.poll(5, s, c, m))
        self.assertIsNone(nav.poll(6, s, c, m))
        m[28].update(world_y=176)
        self.assertIsNone(PalaceApproach().poll(1, s, c, m))
        m[28].update(world_y=215)
        q.update(gauge_full=0)
        self.assertIsNone(PalaceApproach().poll(1, s, c, m))

    def test_low_health_swordsman_uses_one_water_troop_order_against_reinforcements(self):
        s, c, m = wave()
        s.update(section_signal=3)
        c[36].update(hp=5)
        p, q = s["players"].values()
        p.update(weapon_id_hint="0x0262", hud_item_id="0x0223",
                 item_candidates=[dict(id="0x0223", count=1, slot=1)])
        q.update(gauge_full=0)
        m[36].update(world_x=976)
        m[37].update(world_x=797)
        nav = PalaceApproach()
        nav.poll(8, dict(s, players={}), c, m)
        self.assertEqual(nav.poll(9, s, c, m)[0], (D, UP))
        self.assertEqual(nav.poll(10, s, c, m)[0], (0, UP))
        p.update(item_candidates=[], inventory_slot_count=0)
        self.assertEqual(nav.poll(11, s, c, m)[0], (0, UP))
        self.assertIsNone(nav.poll(99, s, c, m))

    def test_last_blade_must_have_an_ally_behind_it_before_the_swordsman_moves_up(self):
        s, c, m = wave()
        s.update(section_signal=4)
        s["players"][1].update(weapon_id_hint="0x0262")
        c[36].update(hp=5)
        c[28].update(role=53, hp=15)
        m[28].update(mode=3, world_x=1385, world_y=210)
        m[36].update(world_x=1204, world_y=211)
        m[37].update(world_x=1375, world_y=205)
        nav = PalaceApproach()
        self.assertIsNone(nav.poll(1, s, c, m))
        m[37].update(world_x=1391)
        self.assertEqual(nav.poll(2, s, c, m)[0][0], UP)
        c[28].update(hp=0)
        self.assertIsNone(nav.poll(3, s, c, m))

    def test_chifeng_pair_intercepts_the_early_blades_at_the_first_wall(self):
        s, c, m = wave(air=True)
        s.update(section_signal=4)
        s["players"][1].update(weapon_id_hint="0x0262")
        m[36].update(world_x=993)
        m[37].update(world_x=993)
        for k, x in enumerate((1034, 1106, 1184), 28):
            m[k].update(world_x=x)
        self.assertEqual(PalaceApproach().poll(1, s, c, m)[0], (LEFT | UP, UP))
        for change in (dict(gauge_full=2), dict(open_panel="items")):
            other = dict(s["players"][2], **change)
            altered = dict(s, players={1: s["players"][1], 2: other})
            self.assertIsNone(PalaceApproach().poll(1, altered, c, m))
        m[28].update(world_x=1040)
        self.assertIsNone(PalaceApproach().poll(1, s, c, m))

    def test_retreat_and_cover_use_two_separate_opportunities(self):
        nav = PalaceApproach()
        s, c, m = wave()
        for f in range(6):
            self.assertEqual(nav.poll(f, s, c, m)[0], (LEFT, UP if f < 3 else DOWN | B))
        self.assertIsNone(nav.poll(50, s, c, m))
        self.assertIsNone(nav.poll(51, s, c, m))
        s, c, m = wave(True)
        self.assertEqual(nav.poll(200, s, c, m)[0], (LEFT | UP, UP))
        ctrl = SimpleNamespace(weapon_routes=SimpleNamespace(approach=nav))
        self.assertEqual([r[4:] for r in attempts(200, ctrl)], [("长枪阵", (1, 2, 3))])
        self.assertIsNone(nav.poll(202, s, c, m))
        self.assertFalse(list(attempts(202, ctrl)))

    def test_no_spend_for_partial_signals_or_an_open_wheel(self):
        for condition in ("meter", "boss", "rim", "swapped", "open", "dead", "missing", "3P", "blind"):
            s, c, m = wave()
            if condition == "meter":
                s["players"][2]["gauge_full"] = 4
            if condition == "boss":
                s["boss"] = {"name": "孙权"}
            if condition == "rim":
                m[28]["world_x"] += 7
            if condition == "swapped":
                s["players"][1]["weapon_id_hint"] = "0x0262"
            if condition == "open":
                s["players"][2]["open_panel"] = "items"
            if condition == "dead":
                c[28]["hp"] = 0
            if condition == "missing":
                m.pop(29)
            if condition == "3P":
                c[38] = dict(hp=10)
            if condition == "blind":
                s["pause_combat"] = True
            self.assertIsNone(PalaceApproach().poll(0, s, c, m), condition)

    def test_wait_for_a_real_jump_over_the_spear(self):
        s, c, m = wave(True)
        for j in range(28, 31):
            m[j]["vertical_offset"] = 0
        self.assertIsNone(PalaceApproach().poll(1, s, c, m))
        m[28]["vertical_offset"] = -90
        m[28]["world_x"] = 1520
        self.assertIsNone(PalaceApproach().poll(1, s, c, m))
        m[28]["world_x"] = 1495
        s["players"][2]["gauge_full"] = 3
        self.assertIsNone(PalaceApproach().poll(1, s, c, m))
