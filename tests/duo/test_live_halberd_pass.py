"""Observe chapter-six transitions and inventory receipts without an emulator."""
import unittest
from types import SimpleNamespace
from unittest.mock import Mock

if __package__:
    from .live_halberd import HALBERD, SPEAR, Swap
    from .live_halberd_pass import HalberdPass
    from .live_items import WATER, XIAHOU_SEAL
    from .live_mountain_tiger import SpearTiger
    from .pgm import A, B, C, D, DOWN, LEFT, RIGHT, UP
    from .test_live_tactics import body, pack, scene
else:
    from live_halberd import HALBERD, SPEAR, Swap
    from live_halberd_pass import HalberdPass
    from live_items import WATER, XIAHOU_SEAL
    from live_mountain_tiger import SpearTiger
    from pgm import A, B, C, D, DOWN, LEFT, RIGHT, UP
    from test_live_tactics import body, pack, scene


def actor(role, hp):
    return dict(role=role, form=role, hp=hp)


class PassTests(unittest.TestCase):
    def setUp(self):
        self.s, self.c, self.m = scene(seat=2)
        self.s.update(chapter=6, chapter_signal=6, phase_byte=0, section_signal=0,
                      enemies=[], edge_attacks=[], timer_hint=98)
        self.p = self.s["players"][1] = scene(who=5)[0]["players"][1]
        self.q = self.s["players"][2]
        self.p["weapon_id_hint"] = "0x0262"
        pack(self.p, ("0x022A", 3), (XIAHOU_SEAL, 3))
        pack(self.q, (SPEAR, 1), ("0x0212", 1))
        self.m[36], self.m[37] = body(150, 190), body(130, 190)
        self.c[36], self.c[28] = actor(5, 80), actor(47, 0)
        self.ai = SimpleNamespace(label="常规", _base_decision=Mock(return_value=(RIGHT, RIGHT)),
                                  tactics=SimpleNamespace(items=SimpleNamespace(active=False, pending=False)),
                                  special=SimpleNamespace(active=False), chains=Mock(), plans={2: "old"})
        self.swap = Swap()
        self.swap.confirmed = HALBERD
        self.route = HalberdPass(self.ai, self.swap)

    def tick(self, f):
        return self.route.decide(self.ai, f, self.s, self.c, self.m)

    def test_single_owner_missing_hud_or_motion_preserves_controls(self):
        self.assertIs(self.ai.endgame.weapon, self.route)
        self.assertIs(self.route.swap, self.swap)
        self.assertNotIn(self.ai, vars(self.route).values())
        self.assertIsNone(self.route.poll(1, self.s, self.c, self.m, (RIGHT, RIGHT), False))
        self.ai._base_decision.return_value = (UP, A | B)
        del self.s["players"][1]
        self.assertEqual(self.tick(1), (UP, A | B))
        self.s["players"][1] = self.p
        self.m.pop(37)
        self.assertEqual(self.tick(2), (UP, A | B))
        self.assertEqual(self.ai._base_decision.call_count, 2)

    def test_halberd_protects_escape_and_cancels_blocked_special(self):
        self.ai._base_decision.return_value = (LEFT, A | B)
        self.assertEqual(self.tick(40), (LEFT, A | B))
        self.ai._base_decision.return_value = (LEFT, RIGHT | B)
        self.assertEqual(self.tick(41), (LEFT, 0))
        self.swap.confirmed = None
        self.assertEqual(self.tick(42), (LEFT, RIGHT | B))

    def test_captain_gold_then_spear_array_while_halberd_held(self):
        self.c[28] = actor(47, 94)
        self.assertEqual(self.tick(10), (D, UP))
        self.assertEqual(self.tick(13), (0, DOWN | B))
        self.assertFalse(self.swap.active)

    def test_first_palisade_waits_for_both_lanes(self):
        self.c[28] = actor(60, 59)
        self.tick(1)
        self.c[28]["hp"] = 0
        self.s["sprites"] += [[x, 100, 128, 86, 8, 0, 0x78BF9C] for x in (150, 350)]
        self.assertEqual(self.tick(2), (0, RIGHT))
        self.m[37] = body(165, 190)
        self.assertEqual(self.tick(3), (D, DOWN))
        self.assertEqual(self.tick(7), (0, UP | A))

    def test_stage_after_captain_wait_for_live_mounted_boss_and_ground(self):
        self.c[28] = actor(47, 2)
        self.tick(1)
        self.c[28]["hp"] = 0
        self.tick(2)
        for f in range(3, 18):
            self.assertFalse(self.tick(f)[1] & (C | D))
        self.assertFalse(self.swap.active)
        self.c[28], self.m[28] = actor(42, 704), body(230, 190, 1)
        self.m[37] = body(130, 191, 6, -30)
        self.assertFalse(self.tick(18)[1] & (C | D))
        self.m[37] = body(130, 191)
        self.tick(19)
        self.tick(20)
        self.assertEqual(self.tick(21), (RIGHT, D))
        self.assertNotIn(2, self.ai.plans)
        self.ai.chains.cancel.assert_called_once()
        self.assertEqual(self.swap.confirmed, HALBERD)
        self.q["weapon_id_hint"] = SPEAR
        pack(self.q, (HALBERD, 1), ("0x0212", 1))
        self.assertEqual(self.tick(22), (RIGHT, 0))
        self.assertEqual(self.swap.confirmed, SPEAR)

    def test_tiger_spacing_is_private_and_stops_at_dismount(self):
        self.swap.confirmed = SPEAR
        self.q["weapon_id_hint"] = SPEAR
        pack(self.q, (HALBERD, 1))
        self.c[28], self.m[28] = actor(42, 704), body(170, 190)
        self.c[36], self.m[36] = actor(29, 65), body(130, 190)
        tiger = SpearTiger(1, 3, 29, close_mount=True)
        self.ai.mountain_ride = SimpleNamespace(spear_tiger=tiger)
        self.tick(2)
        classic = SpearTiger(1, 3, 29, close_mount=True)
        self.assertEqual(classic._seat(3, self.s, self.c, self.m, 36, False), RIGHT | A)
        self.assertEqual(classic._seat(3, self.s, self.c, self.m, 37, False), DOWN)
        self.assertEqual(tiger._seat(3, self.s, self.c, self.m, 36, False), RIGHT)
        self.assertEqual(tiger._seat(3, self.s, self.c, self.m, 37, False), RIGHT)
        self.m[37] = body(140, 171)
        self.assertEqual(tiger._seat(4, self.s, self.c, self.m, 37, False), DOWN)
        self.m[37] = body(140, 201)
        self.assertEqual(tiger._seat(5, self.s, self.c, self.m, 37, False), UP)
        self.assertEqual(tiger._seat(6, self.s, self.c, self.m, 37, True), DOWN)

    def test_restore_only_after_foot_hp_zero_and_clearance(self):
        self.q["weapon_id_hint"], self.swap.confirmed = SPEAR, SPEAR
        pack(self.q, (HALBERD, 1))
        self.c[28] = actor(42, 200)
        self.tick(1)
        self.c[28] = actor(45, 192)
        self.tick(2)
        self.s["section_signal"] = 1
        self.c[29], self.m[29] = actor(58, 55), body(240, 210)
        self.s["enemies"] = [dict(slot=2)]
        self.assertEqual(self.tick(3), (RIGHT, RIGHT))
        self.c[28]["hp"] = 0
        self.assertEqual(self.tick(4), (RIGHT, RIGHT))
        self.m[29]["world_y"] = 225
        self.assertEqual(self.tick(5), (RIGHT, D))
        self.assertEqual(self.swap.target, HALBERD)

    def test_bridge_turn_then_release_the_player_who_has_landed(self):
        self.c[28] = actor(45, 2)
        self.tick(1)
        self.s.update(timer_hint=6, section_signal=1)
        self.c[28]["hp"] = 0
        self.m[36], self.m[37] = body(1800, 210), body(1885, 235)
        self.assertEqual(self.tick(2), (RIGHT | DOWN, LEFT | DOWN))
        self.s.update(phase_byte=4)
        self.m[36], self.m[37] = body(1800, 245), body(1844, 231)
        self.assertEqual(self.tick(3), (0, DOWN))

    def test_water_requires_witnessed_exchange_and_clear_bank(self):
        self.s.update(phase_byte=4, section_signal=3, drops=[dict(item_id=WATER, center_x=39, lane_y=221)])
        rows = [(code, 1) for code in ("0x022D", "0x0225", "0x0226", "0x022A", "0x0212", "0x0218", "0x021E")]
        pack(self.p, ("0x022C", 3), *rows)
        pack(self.q, (SPEAR, 1), *rows)
        self.p.update(gauge_full=1, center_x=230)
        self.m[36], self.m[37] = body(1230, 220), body(1110, 220, 6)
        for j, role in enumerate((55, 68, 68), 28):
            self.c[j] = actor(role, 0)
        self.swap.confirmed = None
        self.assertEqual(self.tick(1), (RIGHT, RIGHT))
        self.swap.confirmed = HALBERD
        self.c[30]["hp"] = 1
        self.assertNotEqual(self.tick(2)[0], B | C)
        self.c[30]["hp"] = 0
        self.assertEqual(self.tick(3), (B | C, RIGHT))
        self.assertIsNone(self.route.bottle.taken)
        pack(self.p, (WATER, 1), *rows)
        self.tick(4)
        self.assertEqual(self.route.bottle.taken, 4)

    def test_snakes_receive_one_lightning_then_both_move_low(self):
        self.s.update(phase_byte=2, section_signal=3)
        self.c[28], self.c[29] = actor(72, 10), actor(71, 8)
        self.m[29] = body(170, 200)
        self.assertEqual(self.tick(120), (LEFT, RIGHT | DOWN))
        self.assertEqual(self.tick(124), (RIGHT | B, RIGHT | DOWN))
        self.assertEqual(self.tick(133), (RIGHT | DOWN, RIGHT | DOWN))

    def test_count_only_dead_barrels_and_stagger_spike_crossing(self):
        self.s.update(phase_byte=2, section_signal=4)
        self.c[28], self.c[29] = actor(64, 120), actor(65, 120)
        self.m[29] = body(220, 210)
        self.assertEqual(self.tick(21), (RIGHT, 0))
        self.c[28]["hp"] = 0
        self.c[29] = actor(65, 0)
        self.tick(22)
        self.assertEqual(self.route.kills[65], 1)
        self.c[28] = actor(65, 50)
        self.tick(23)
        self.c[28]["hp"] = 0
        self.m[36], self.m[37] = body(1244, 245), body(1238, 245)
        self.assertEqual(self.tick(24), (DOWN, 0))
        self.assertEqual(self.tick(53), (RIGHT, 0))
        self.assertEqual(self.tick(54), (RIGHT, RIGHT | B))
        self.assertEqual(self.tick(59), (RIGHT, RIGHT))
        self.assertEqual(self.route.kills[65], 2)

    def test_water_before_crane_then_no_dragon_debit(self):
        self.s.update(phase_byte=2, section_signal=4)
        self.p["gauge_full"] = 0
        self.route.kills[65] = 4
        pack(self.p, (WATER, 1))
        self.assertEqual(self.tick(200), (D, RIGHT))
        pack(self.p, (XIAHOU_SEAL, 3))
        self.p["gauge_full"] = 5
        self.assertEqual(self.tick(201), (0, RIGHT))
        self.c[29], self.m[29] = actor(44, 302), body(190, 190, 2, -80)
        self.p["gauge_full"] = self.q["gauge_full"] = 0
        self.assertEqual(self.tick(202), (DOWN, DOWN))
        self.assertEqual(self.tick(206), (RIGHT | DOWN, UP | A))
        self.assertEqual(self.swap.confirmed, HALBERD)

    def test_meat_to_lower_hp_then_select_spear_without_using_it(self):
        self.s.update(phase_byte=2, section_signal=4)
        self.c[29] = actor(44, 80)
        self.m[29] = body(1680, 218, 2, -85)
        self.m[36], self.m[37] = body(1729, 216), body(1664, 216)
        self.c[37]["hp"] = 42
        self.tick(11)
        self.c[29]["hp"] = 0
        self.tick(12)
        self.c[29]["hp"] = 1
        self.m[29]["mode"] = 1
        self.s.update(camera=dict(x=1500, y=16), drops=[dict(observed_heal_pixels=38, center_x=164, lane_y=200)])
        self.assertEqual(self.tick(13), (0, A))
        self.c[37]["hp"] = 80
        pack(self.q, (SPEAR, 1), ("0x0212", 1), selected=2)
        for f in range(14, 18):
            self.tick(f)
        self.assertEqual(self.tick(18)[1], C)
        self.assertFalse(self.swap.active)

    def test_bear_deaths_select_seal_and_keep_spear_in_pack(self):
        self.s.update(phase_byte=8, section_signal=5)
        for j in (28, 29, 30):
            self.c[j], self.m[j] = actor(67, 140), body(260, 188)
        self.tick(100)
        self.c[28]["hp"] = self.c[29]["hp"] = 0
        self.tick(101)
        self.assertIsNone(self.route.seal)
        self.c[30]["hp"] = 0
        self.assertEqual(self.tick(102), (C, 0))
        self.assertFalse(self.swap.active)
        self.c[28] = actor(44, 704)
        self.assertFalse(self.tick(103)[1] & D)
        self.assertIsNone(self.route.kings)

    def test_first_ruler_hands_off_swap_but_keeps_halberd_during_introduction(self):
        self.s.update(phase_byte=8, section_signal=5)
        self.c[29], self.m[29] = actor(9, 704), body(250, 180, 12)
        self.assertEqual(self.tick(20), (0, 0))
        controller = self.route.kings
        self.assertIs(controller.swap, self.swap)
        self.c[30], self.m[30] = actor(22, 704), body(270, 210, 12)
        self.assertEqual(self.tick(21), (0, 0))
        self.assertIs(self.route.kings, controller)
        self.assertFalse(self.swap.active)

    def test_kings_have_exclusive_handoff_or_keep_baseline(self):
        self.s.update(phase_byte=8)
        self.c[29], self.m[29] = actor(9, 704), body(250, 180, 12)
        delegate = self.route.kings = Mock()
        delegate.poll.side_effect = [("等双王", 0, DOWN), None]
        self.assertEqual(self.tick(10), (0, DOWN))
        self.assertEqual(self.ai.label, "等双王")
        self.assertEqual(self.tick(11), (RIGHT, RIGHT))
        self.assertEqual(self.ai._base_decision.call_count, 2)
        self.assertEqual(delegate.poll.call_count, 2)
