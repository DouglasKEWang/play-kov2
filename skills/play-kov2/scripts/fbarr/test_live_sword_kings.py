"""Verified Cao Ren + White Tiger opening. Retain the final charge while the rulers split."""
import unittest
from types import SimpleNamespace

if __package__:
    from .live_casts import attempts
    from .live_seal_kings import CAO_REN_SEAL, DRAGON, SAILORS, TIGER, WATER, SealKings
    from .pgm import C, D, LEFT, RIGHT
    from .test_live_tactics import body, pack
    from .test_live_twin_kings import entry
else:
    from live_casts import attempts
    from live_seal_kings import CAO_REN_SEAL, DRAGON, SAILORS, TIGER, WATER, SealKings
    from pgm import C, D, LEFT, RIGHT
    from test_live_tactics import body, pack
    from test_live_twin_kings import entry


def troops():
    s, c, m = entry()
    a, b = s["players"][1], s["players"][2]
    for p, gear in ((a, "0x026F"), (b, "0x026D")):
        p.update(equipment_slot_count=1, equipment_candidates=[dict(id=gear, count=1, slot=1)],
                 lives_with_current=1)
    a.update(weapon_id_hint="0x0262")
    pack(a, (SAILORS, 2), (CAO_REN_SEAL, 4))
    pack(b, ("0x022B", 2), (WATER, 1), (TIGER, 1))
    c[34] = dict(role=56, form=56, hp=61)
    m.update({29: body(1680, 177), 30: body(1708, 223), 34: body(1188, 184),
              36: body(1384, 168), 37: body(1476, 183)})
    return s, c, m


class SwordRulers(unittest.TestCase):
    def test_wait_until_both_rulers_can_advance_and_only_one_wheel(self):
        s, c, m = troops()
        ctl = SealKings()
        m[29] = body(1700, 177)
        self.assertIsNone(ctl.poll(40, s, c, m))
        m[29]["world_x"] = 1680
        self.assertEqual(ctl.poll(41, s, c, m)[1:], (C, RIGHT))
        self.assertIsNone(ctl.lance.wheel)
        self.assertEqual(ctl.fan.paid, [])
        m[34]["world_x"] += 5
        self.assertIsNone(ctl.poll(42, s, c, m))

    def test_other_teams_and_inventory_are_not_reassigned(self):
        for code in (WATER, TIGER):
            s, c, m = troops()
            pack(s["players"][2], (code, 1))
            self.assertIsNone(SealKings().poll(0, s, c, m))
        for slot, attr, value in ((1, "weapon_id_hint", "0x024D"), (1, "lives_with_current", 2),
                                  (2, "gauge_full", 2), (2, "equipment_slot_count", None)):
            s, c, m = troops()
            s["players"][slot][attr] = value
            self.assertIsNone(SealKings().poll(0, s, c, m))
        s, c, m = troops()
        pack(s["players"][1], (CAO_REN_SEAL, 4), (DRAGON, 1))
        self.assertIsNone(SealKings().poll(0, s, c, m))

    def test_remember_single_cao_ren_and_verify_tiger_before_water(self):
        s, c, m = troops()
        ctl = SealKings()
        pack(s["players"][1], (CAO_REN_SEAL, 4))
        self.assertEqual(ctl.poll(90, s, c, m)[1:], (D, RIGHT))
        c[36]["role"] = 26
        s["players"][1]["weapon_id_hint"] = None
        self.assertEqual(ctl.poll(91, s, c, m)[2], C)
        self.assertEqual(ctl.fan.paid, [CAO_REN_SEAL])
        self.assertEqual(ctl.lance.wheel.code, TIGER)
        self.assertFalse(ctl.lance.paid)
        self.assertIsNone(ctl.poll(93, s, c, m))

    def fighting(self):
        s, c, m = troops()
        k = SealKings()
        k._sword_start(10, s, c, m, (29, 30))
        k.fan.paid = [CAO_REN_SEAL, CAO_REN_SEAL]
        k.lance.paid = [TIGER]
        k.fan.want = None
        c[36]["role"] = 26
        s["players"][1]["weapon_id_hint"] = None
        return k, s, c, m

    def test_water_only_after_tiger_payment_and_both_opponents_knocked_away(self):
        for unsafe in (True, False):
            k, s, c, m = self.fighting()
            c[29]["hp"] = 425
            m[36], m[37] = body(1674, 247, 6), body(1482, 247)
            m[29], m[30] = body(1670, 247, 8, -6), body(1029, 246, 3 if unsafe else 8)
            k.poll(11, s, c, m)
            if unsafe:
                self.assertIsNone(k.lance.wheel)
            else:
                self.assertEqual(k.lance.wheel.code, WATER)
                self.assertEqual(k.lance.paid, [TIGER])

    def test_last_charge_is_for_a_launch_during_cao_ren_recovery(self):
        for recovering, ready in ((False, False), (True, True)):
            k, s, c, m = self.fighting()
            k.lance.paid.append(WATER)
            s["players"][2]["gauge_full"] = 1
            k.fan.ready = 14 if recovering else 11
            m[36], m[37] = body(1440, 247), body(1385, 247)
            m[29], m[30] = body(1528, 247, 8, -61), body(1870, 247, 3)
            c[29]["hp"], c[30]["hp"] = 225, 206
            k.poll(11, s, c, m)
            self.assertEqual(k.spear[0] == "46B", ready)

    def test_low_spear_blocks_first_and_rider_guards_final_rise(self):
        k, s, c, m = self.fighting()
        k.fan.paid.append(CAO_REN_SEAL)
        k.lance.paid.append(WATER)
        c[29]["hp"], c[30]["hp"], c[37]["hp"] = 190, 135, 18
        m[37] = body(1700, 247, 8, -25)
        m[36] = body(1598, 247, 6)
        k.poll(11, s, c, m)
        self.assertEqual(k.lance.escape, (C, 30))
        self.assertIsNone(k.fan.escape)
        c[29]["hp"], c[30]["hp"] = 1, 10
        m[36]["mode"] = 2
        decision = k.poll(12, s, c, m)
        self.assertEqual(k.fan.escape, (C, 30))
        self.assertTrue(decision[1] & C)

    def test_spend_shell_off_axis_only_if_lingering_attack_may_kill_spear(self):
        for y, hp, use in ((210, 7, False), (245, 20, False), (245, 7, True)):
            with self.subTest(y=y, hp=hp):
                k, s, c, m = self.fighting()
                k.lance.paid.append(WATER)
                k.fan.paid.append(CAO_REN_SEAL)
                c[29]["hp"], c[30]["hp"], c[37]["hp"] = 0, 10, hp
                m[30], m[36], m[37] = body(1431, 199, 3), body(1699, 245), body(1679, y)
                pack(s["players"][2], ("0x022C", 3), ("0x0215", 1))
                k.poll(11, s, c, m)
                if use:
                    self.assertEqual(k.lance.wheel.code, "0x0215")
                    self.assertNotIn("0x0215", k.lance.paid)
                else:
                    self.assertIsNone(k.lance.wheel)

    def test_only_current_action_reaches_cast_log(self):
        d = SealKings()
        d.scene, d.last = "sword", 14
        d.fan.move = 10, "236B", LEFT, 26, 29
        d.lance.move = 11, "46B", RIGHT, 13, 30
        ctl = SimpleNamespace(twin_kings=SimpleNamespace(dry=d))
        self.assertEqual(list(attempts(14, ctl)), [
            (1, 10, LEFT, "236B", "曹仁天马行空", (2,)), (2, 11, RIGHT, "46B", "猛龙出闸", (3,))])
        self.assertEqual(list(attempts(15, ctl)), [])
