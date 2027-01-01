"""Seat-specific choice of supplies and combat tools on the Wu road."""
import unittest

if __package__:
    from .live_gate_loot import GateLoot, BOOK, HERB, TIGER
    from .live_duo_turtle import Turtle
    from .live_palace_approach import PalaceApproach
    from .live_wu_cabin import SMOKE, RIPPLES
    from .pgm import A, B, D, LEFT, RIGHT, UP
    from .test_live_duo import pair, stack
else:
    from live_gate_loot import GateLoot, BOOK, HERB, TIGER
    from live_duo_turtle import Turtle
    from live_palace_approach import PalaceApproach
    from live_wu_cabin import SMOKE, RIPPLES
    from pgm import A, B, D, LEFT, RIGHT, UP
    from test_live_duo import pair, stack


def post_fight():
    s, c, m = pair()
    s.update(chapter=5, chapter_signal=7, phase_byte=0, section_signal=1,
             timer_hint=9, boss=None, enemies=[], edge_attacks=[])
    c[28].update(role=36, hp=0)
    for i in (1, 2):
        s["players"][i].update(sprite_index=0, inventory_slot_count=0, panel_closed=True,
                                center_x=112, lane_y=164)
        m[i+35].update(mode=2, vertical_offset=0)
    return s, c, m


class Rewards(unittest.TestCase):
    def test_low_hp_use_needs_hud_confirmation_and_hp_gain(self):
        s, c, m = post_fight()
        c[36]["hp"] = 10
        gate = GateLoot()
        s["drops"] = [dict(item_id=HERB, center_x=109, lane_y=160)]
        self.assertEqual(gate.poll(10, s, c, m, busy=False)[0], (A, 0))
        p = s["players"][1]
        stack(p, HERB)
        s["drops"] = []
        self.assertEqual(gate.poll(25, s, c, m, busy=False)[0], (D, 0))
        self.assertFalse(gate.healed)
        p.update(inventory_slot_count=0, item_candidates=[])
        self.assertEqual(gate.poll(26, s, c, m, busy=False)[0], (0, 0))
        self.assertFalse(gate.healed)
        c[36]["hp"] += 30
        gate.poll(27, s, c, m, busy=False)
        self.assertTrue(gate.healed)
        self.assertTrue(gate.spent)

    def test_not_in_battle_or_when_timeout_imminent(self):
        s, c, m = post_fight()
        s["drops"] = [dict(item_id=HERB, center_x=105, lane_y=163)]
        for overrides in (dict(transition=True), dict(timer_hint=3), dict(prompt="dialogue"),
                          dict(edge_attacks=[{"slot": 2}]), dict(enemies=[{"slot": 2}])):
            self.assertIsNone(GateLoot().poll(10, dict(s, **overrides), c, m, busy=False))
        self.assertIsNone(GateLoot().poll(10, s, c, m, busy=True))
        c[36]["hp"] = 10
        s["pause_combat"] = True
        self.assertEqual(GateLoot().poll(10, s, c, m, busy=False)[0], (0, 0))

    def test_reserve_last_slot_for_tiger_without_stealing_cover(self):
        s, c, m = post_fight()
        s["drops"] = [dict(item_id=code, center_x=x, lane_y=164)
                      for code, x in ((HERB, 200), (TIGER, 95))]
        p = s["players"][2]
        stack(p, BOOK, 2)
        codes = ["0x0212", "0x0215", "0x0218", "0x022D", "0x0226", "0x021E"]
        p["item_candidates"].extend(dict(id=item, count=1, slot=i) for i, item in enumerate(codes, 2))
        p["inventory_slot_count"] = 7
        gate = GateLoot()
        self.assertEqual(gate.cover(0, s, c, m, (A, RIGHT))[0], (A, LEFT))
        self.assertIsNone(gate.cover(1, s, c, m, (A, A | B)))
        self.assertIsNone(gate.cover(1, dict(s, edge_attacks=[{}]), c, m, (A, RIGHT)))
        self.assertIsNone(gate.cover(1, dict(s, enemies=[{"slot": 2}]), c, m, (A, RIGHT)))
        c[37]["hp"] = 32
        self.assertIsNone(gate.cover(2, s, c, m, (A, RIGHT)))

    def test_approach_adjacent_fire_cart_from_the_free_side(self):
        s, c, m = post_fight()
        s["camera"] = {"x": 1013, "y": 33}
        tiger = dict(item_id=TIGER, center_x=192, lane_y=170)
        cart = dict(item_id="0x0224", center_x=222, lane_y=177)
        s["drops"] = [tiger, cart]
        q = s["players"][2]
        q.update(center_x=196, lane_y=176)
        m[37].update(world_x=1201, world_y=209)
        gate = GateLoot()
        self.assertEqual(gate._take(1, 2, TIGER, tiger, q, m[37], s), LEFT | UP)
        m[37].update(world_x=1190, world_y=204)
        self.assertEqual(gate._take(5, 2, TIGER, tiger, q, m[37], s), A)
        self.assertEqual(gate._take(6, 2, TIGER, tiger, q, m[37], s), 0)


class DryGround(unittest.TestCase):
    def test_second_lotus_needs_a_real_residual_threat(self):
        for phase in (2, 3):
            s, c, m = post_fight()
            s.update(section_signal=phase, phase_byte=2)
            q = s["players"][2]
            stack(q, "0x022D", 2)
            a, b = m[36], m[37]
            a.update(world_x=378, world_y=180)
            b.update(world_x=335, world_y=185)
            ids = list(range(28, 28 + phase))
            for j in ids:
                m[j] = dict(mode=2, world_x=408 if j == 28 else 186, world_y=214, vertical_offset=0)
            corridor = Turtle()
            corridor.tried = corridor.skip_ice = True
            corridor.volley_end = 12
            ask = lambda f: corridor._follow_lotus(f, s, m, ids, q, a, b)
            self.assertIsNone(ask(12))
            self.assertIsNone(ask(58))
            m[28]["world_x"] = 430
            self.assertIsNone(ask(35))
            m[28]["world_x"] = 408
            s["pause_combat"] = True
            self.assertIsNone(ask(37))
            s["pause_combat"] = False
            self.assertEqual(ask(38)[0], (RIGHT, D))
            self.assertEqual(ask(39)[0], (RIGHT, 0))
            self.assertIsNone(ask(51))

    def test_shield_intercept_requires_the_leap_and_direction(self):
        s, c, m = post_fight()
        s.update(section_signal=3, phase_byte=3)
        stack(s["players"][1], SMOKE, 2)
        a, b = m[36], m[37]
        a.update(world_x=640, world_y=189)
        b.update(world_x=828, world_y=204)
        c[28].update(role=59, hp=55)
        m[28].update(mode=1, world_x=969, world_y=208, vertical_offset=-20)
        wet = [*s["sprites"], (0, 0, 0, 0, 0, 0, next(iter(RIPPLES)))]
        self.assertIsNone(PalaceApproach()._cover(0, dict(s, sprites=wet), c, m, None))
        self.assertIsNone(PalaceApproach()._cover(0, dict(s, sprites=[]), c, m, None))
        p = PalaceApproach()
        self.assertEqual(p._cover(0, s, c, m, None)[0], (D, RIGHT))
        self.assertEqual(p._cover(1, s, c, m, 0)[0], (0, RIGHT))
        m[28]["mode"] = 3
        self.assertIsNone(PalaceApproach()._cover(1, s, c, m, 0))
        m[28]["mode"] = 1
        s["sprites"][0][5] = 1
        self.assertIsNone(PalaceApproach()._cover(2, s, c, m, 1))


if __name__ == "__main__":
    unittest.main()
