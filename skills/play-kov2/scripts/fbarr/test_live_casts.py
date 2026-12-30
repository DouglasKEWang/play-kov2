"""A button edge, meter spend and damage must not be counted interchangeably."""
import unittest
from types import SimpleNamespace as NS

if __package__:
    from .live_casts import CastReview, attempts
    from .pgm import LEFT, RIGHT, B, DOWN, UP
    from .live_moves import motion_key
else:
    from live_casts import CastReview, attempts
    from pgm import LEFT, RIGHT, B, DOWN, UP
    from live_moves import motion_key


class TestCastReview(unittest.TestCase):
    def setUp(self):
        self.w = CastReview()
        self.p = dict(character_id=11, lives_with_current=1, weapon_id_hint="0x0243", gauge_full=2)
        self.s = dict(chapter=4, phase_byte=1, players={2: self.p})
        self.targets = {2: dict(role=63, hp=50), 3: dict(role=52, hp=65)}
        self.ctrl = NS(enemy_hp=self.targets, sweep=NS(frame=None, active=((2,), 40, RIGHT, True), targets=(2, 3),
                                                       rider_frame=None, rider_cast=None))

    def at(self, t, key=None):
        self.ctrl.sweep.frame = 40+t
        if key is None:
            key = motion_key("236B", RIGHT, t) or 0
        return self.w.observe(40+t, self.s, self.ctrl, (0, key))

    def press(self):
        self.assertEqual(self.at(0)[0]["slots"], [2, 3])
        for t in range(1, 6):
            self.assertEqual(self.at(t), [])
        self.assertEqual([e["event"] for e in self.at(6)], ["已按B"])

    def test_relay_verifies_the_real_four_frame_input_and_both_gauges(self):
        self.s.update(chapter=3, phase_byte=1)
        self.s["players"][1] = dict(character_id=5, lives_with_current=2, weapon_id_hint="0x024C", gauge_full=3)
        self.targets[1] = dict(role=32, hp=704)
        for seat, move, start, down, press in (
                (1, "八阵图", 100, UP, DOWN | B), (2, "子龙朱雀", 213, DOWN, UP | B)):
            self.ctrl.relay = NS(stage=move, slot=1, start=100, launch=213)
            self.ctrl.label = move
            events = []
            for offset in range(10):
                self.ctrl.last_frame = start + offset
                key = down if offset < 4 else press if offset < 8 else 0
                if offset == 8:
                    self.s["players"][seat]["gauge_full"] -= 1
                buttons = (key, 0) if seat == 1 else (0, key)
                events.extend(self.w.observe(start + offset, self.s, self.ctrl, buttons))
            self.assertEqual([e["event"] for e in events], ["准备", "已按B", "确认扣气"])
            self.assertEqual(events[-1]["move"], move)
            self.assertEqual(events[-1]["seat"], seat)

    def test_records_once_each(self):
        self.press()
        self.p["gauge_full"] = 1
        self.targets[2]["hp"] -= 4
        rows = self.at(7)
        self.assertEqual([e["event"] for e in rows], ["确认扣气", "同槽减血"])
        self.assertEqual((rows[1]["start"], rows[1]["slot"], rows[1]["after"]), (40, 2, 46))
        self.targets[2]["hp"] -= 3
        self.assertEqual(self.at(8), [])
        self.targets[3]["hp"] -= 40
        self.assertEqual(self.at(9)[0]["slot"], 3)
        self.assertFalse(self.w.pending)

    def test_spear_command_continues_while_partner_selects_cao_ren(self):
        order = NS(done=False, last=50, actions=[None, (50, 13, "28B", LEFT, 29)])
        opening = NS(last=50, done=False, sun=29, cao=30, open=None, launch=None,
                     repeat=None, motion=[None, None], relief=order)
        ctrl = NS(enemy_hp=self.targets, twin_kings=NS(bagua=opening))
        self.s.update(phase_byte=8, chapter=6)
        seen = []
        for t in range(8):
            order.last = opening.last = 50+t
            if t == 1:
                self.s["players"][1] = dict(open_panel="items")
                self.s["pause_combat"] = True
            if t == 6:
                self.p["gauge_full"] -= 1
            seen.extend(self.w.observe(50+t, self.s, ctrl, (0, motion_key("28B", LEFT, t))))
        self.assertEqual([r["event"] for r in seen], ["准备", "已按B", "确认扣气"])
        self.assertEqual(seen[0]["slots"], [2])
        self.assertEqual(seen[-1]["after"], 1)
        order.actions[1] = (58, 13, "28B", LEFT, 29)
        order.last = opening.last = 58
        self.assertEqual(self.w.observe(58, self.s, ctrl, (0, DOWN)), [])

    def test_own_panel_never_confirms_an_attack(self):
        self.assertTrue(self.at(0))
        self.s["pause_combat"] = True
        self.p["open_panel"] = "items"
        self.at(1)
        self.assertFalse(self.w.pending)

    def test_dual_rulers_two_confirmed_launches_share_the_original_targets(self):
        opening = NS(last=150, done=False, sun=29, cao=30, open=150, launch=None,
                     repeat=None, motion=[None, None])
        ctrl = NS(twin_kings=NS(bagua=opening))
        self.assertEqual(list(attempts(150, ctrl)), [(1, 150, RIGHT, "82B", "八阵图", (2, 3))])
        for field, frame in (("launch", 208), ("repeat", 305)):
            setattr(opening, field, frame)
            opening.last = frame
            self.assertEqual(list(attempts(frame, ctrl)), [
                (2, frame, RIGHT, "28B", "子龙朱雀", (2, 3))])
            self.assertFalse(list(attempts(frame+1, ctrl)))
        opening.last = 480
        opening.motion[1] = 480, 30, "28B", LEFT
        self.assertEqual(list(attempts(480, ctrl)), [(2, 480, LEFT, "28B", "子龙朱雀", (3,))])
        opening.done = True
        self.assertFalse(list(attempts(480, ctrl)))

    def test_palace_cover_records_actual_direction_and_new_targets(self):
        palace = NS(last_cover=80, fire=80, cover_targets=(2, 4))
        ctrl = NS(weapon_routes=NS(palace=palace))
        self.assertEqual(list(attempts(80, ctrl)), [(2, 80, LEFT, "41236B", "火弓阵", (2, 4))])
        self.assertFalse(list(attempts(81, ctrl)))
        palace.last_cover, palace.volley, palace.cover_targets = 130, 130, (3,)
        self.assertEqual(list(attempts(130, ctrl)), [(2, 130, RIGHT, "82B", "长枪阵", (3,))])
        palace.cover_targets = ()
        self.assertFalse(list(attempts(130, ctrl)))

    def test_gate_finisher_is_separate_from_the_prior_phoenix(self):
        battle = NS(last=80, done=False, turn=10, renewed=True, bird=37, closing=(80, "46B"))
        ctrl = NS(weapon_routes=NS(gate=battle))
        self.assertEqual(list(attempts(80, ctrl)), [(2, 80, RIGHT, "46B", "猛龙出闸", (1,))])
        battle.last = 86
        self.assertFalse(list(attempts(86, ctrl)))
        battle.last, battle.closing = 120, (120, "28B", LEFT)
        self.assertEqual(list(attempts(120, ctrl)), [(2, 120, LEFT, "28B", "子龙朱雀", (1,))])

    def test_defense_interrupts_before_b(self):
        self.at(0)
        self.assertEqual(self.at(1, 0)[0]["event"], "按键前中断")
        self.p["gauge_full"] = 1
        self.assertEqual(self.at(2), [])

    def test_damage_can_precede_no_spend(self):
        self.press()
        self.targets[2]["hp"] -= 5
        self.assertEqual([e["event"] for e in self.at(7)], ["同槽减血"])
        events = [e["event"] for t in range(8, 27) for e in self.at(t)]
        self.assertEqual(events, ["未确认扣气"])

    def test_cannot_credit_a_reused_slot_or_a_disappearance(self):
        self.press()
        self.targets[2] = dict(role=58, hp=12)
        del self.targets[3]
        self.p["gauge_full"] = 1
        self.assertEqual([e["event"] for e in self.at(7)], ["确认扣气"])
        self.assertFalse(self.w.pending)

    def test_meter_can_disappear_briefly_during_a_special(self):
        self.press()
        del self.s["players"][2]
        for t in (7, 8, 9):
            self.assertEqual(self.at(t, 0), [])
        self.s["players"][2] = self.p
        self.p["gauge_full"] = 1
        self.assertEqual([e["event"] for e in self.at(10)], ["确认扣气"])

    def test_real_debit_after_a_blink_during_the_same_held_b(self):
        self.press()
        del self.s["players"][2]
        self.assertEqual(self.at(7), [])
        self.p["gauge_full"] = 1
        self.s["players"][2] = self.p
        self.assertEqual([x["event"] for x in self.at(8)], ["确认扣气"])

    def test_b_pressed_again_after_release_does_not_bridge_missing_seat(self):
        self.press()
        del self.s["players"][2]
        self.at(7, 0)
        self.at(8)
        self.assertFalse(self.w.pending)
        self.s["players"][2] = dict(self.p, gauge_full=1)
        self.assertFalse(self.at(9, 0))

    def test_the_last_survivor_can_vanish_without_a_scene_change(self):
        self.press()
        del self.s["players"][2]
        self.s["pause_combat"] = True
        for t in (7, 8, 9, 10):
            self.assertEqual(self.at(t, 0), [])
        self.s["players"][2] = self.p
        self.s["pause_combat"] = False
        self.p["gauge_full"] = 1
        self.assertEqual([e["event"] for e in self.at(11)], ["确认扣气"])

    def test_do_not_credit_an_extended_absence_or_a_revival(self):
        self.press()
        del self.s["players"][2]
        for t in range(7, 13):
            self.assertEqual(self.at(t, 0), [])
        self.assertFalse(self.w.pending)
        self.s["players"][2] = self.p
        self.press()
        del self.s["players"][2]
        self.at(7, 0)
        self.s["players"][2] = dict(self.p, lives_with_current=2, gauge_full=1)
        self.assertEqual(self.at(8), [])
        self.assertFalse(self.w.pending)

    def test_scene_and_input_gaps_invalidate(self):
        self.press()
        self.p["gauge_full"] = 1
        self.assertEqual(self.at(8), [])
        self.assertFalse(self.w.pending)
        self.p["gauge_full"] = 2
        self.press()
        self.s["transition"] = True
        self.targets[2]["hp"] -= 5
        self.assertEqual(self.at(7), [])
        self.assertFalse(self.w.pending)

    def test_one_frame_blip_in_a_lit_meter_is_not_a_failed_cast(self):
        self.press()
        self.p.update(gauge_full=None, gauge_pixels=28, position_valid=True)
        self.assertEqual(self.at(7, 0), [])
        self.p["gauge_full"] = 1
        ev = self.at(8, RIGHT)
        self.assertEqual([(e["event"], e["before"], e["after"]) for e in ev], [("确认扣气", 2, 1)])
        self.assertEqual(self.at(9, RIGHT), [])

    def test_blip_needs_a_real_count_and_does_not_survive_a_second_gap(self):
        for changes in ({}, {"gauge_pixels": 0}, {"position_valid": False},
                        {"form_hint": "other"}, {"gauge_full": -1}):
            self.setUp()
            self.press()
            self.p.update(gauge_full=None, gauge_pixels=28, position_valid=True)
            self.p.update(changes)
            result = self.at(7, 0)
            if not changes:
                self.assertEqual(result, [])
                result = self.at(8, 0)
            self.assertEqual([e["event"] for e in result], ["未确认扣气"])
            self.assertFalse(self.w.pending)

    def test_new_b_or_weapon_closes_window(self):
        self.press()
        self.ctrl.sweep.active = None
        self.assertEqual(self.at(7, B)[0]["event"], "未确认扣气")
        self.assertFalse(self.w.pending)
        self.setUp()
        self.press()
        self.p["weapon_id_hint"] = "0x0242"
        self.p["gauge_full"] = 1
        self.assertEqual(self.at(7), [])

    def test_gate_replays_and_new_approaches_report_the_actual_command(self):
        for tail, command, label in (((), "236B", "日月双华"),
                                     (("236B",), "236B", "日月双华"),
                                     (("46B",), "46B", "猛龙出闸")):
            with self.subTest(tail=tail):
                self.setUp()
                self.ctrl.sweep.active = None
                self.s.update(chapter=5, phase_byte=0)
                self.targets[1] = dict(role=36, hp=1056)
                self.ctrl.gate_spear = NS(frame=40, cast=(40, RIGHT, 5) + tail)
                event, = self.at(0, motion_key(command, RIGHT, 0))
                self.assertEqual((event["move"], event["slots"]), (label, [1]))
                for age in range(1, 5 if command == "46B" else 7):
                    self.ctrl.gate_spear.frame = 40+age
                    events = self.at(age, motion_key(command, RIGHT, age))
                self.assertEqual([e["event"] for e in events], ["已按B"])

    def test_gate_scholar_request_counts_the_actual_meter_only(self):
        self.ctrl.sweep.active = None
        self.s.update(chapter=5, phase_byte=0)
        self.targets[1] = dict(role=36, hp=740)
        self.s["players"] = {1: dict(character_id=5, lives_with_current=1, gauge_full=2)}
        self.ctrl.gate_scholar = NS(pulse=(40, RIGHT))
        key = motion_key("46B", RIGHT, 0)
        self.assertEqual(self.w.observe(40, self.s, self.ctrl, (key, 0)), [])
        self.ctrl.gate_scholar.pulse = 41, RIGHT
        events = []
        for age in range(5):
            self.ctrl.gate_scholar.pulse_frame = 41 + age
            key = motion_key("46B", RIGHT, age)
            events.extend(self.w.observe(41+age, self.s, self.ctrl, (key, 0)))
        self.assertEqual([(e["event"], e["seat"], e["move"]) for e in events],
                         [("准备", 1, "落雷术"), ("已按B", 1, "落雷术")])
        self.assertEqual(events[0]["slots"], [1])
        self.s["players"][1]["gauge_full"] = 1
        self.targets[1]["hp"] = 715
        self.assertEqual([e["event"] for e in self.w.observe(46, self.s, self.ctrl, (0, 0))],
                         ["确认扣气", "同槽减血"])

    def test_deck_beasts_and_sun_quan_use_current_enemy_slot_numbers(self):
        self.ctrl.deck = NS(request=(40, 40, (2, 7, "0x0243", 2, 88), RIGHT), targets=(29, 30))
        self.assertEqual(self.at(0)[0]["slots"], [2, 3])
        self.ctrl.beasts = NS(cast=(50, 50, RIGHT, {30}, 2, 88))
        beast = self.at(10, motion_key("28B", RIGHT, 0))
        self.assertEqual([(t["move"], t["slots"]) for t in beast], [("子龙朱雀", [3])])
        self.targets[1] = dict(role=9, hp=1408)
        self.ctrl.audience = NS(cast=(60, 60, RIGHT, 26, 1))
        self.assertEqual(self.at(20, motion_key("236B", RIGHT, 0))[0]["slots"], [1])
        self.assertFalse(self.at(30, motion_key("236B", RIGHT, 0)))

    def test_cats_and_each_sun_quan_relay_need_a_current_decision(self):
        sun = NS(start=240, last=None, last_cast=680, launch=395, swoop=920, flank=1250, rush=2250)
        palace = NS(sun=sun, last_storm=40, storm=40, targets=(1, 3, 4, 5))
        controller = NS(weapon_routes=NS(palace=palace))
        self.assertEqual(list(attempts(40, controller)), [(1, 40, RIGHT, "46B", "落雷术", (1, 3, 4, 5))])
        for frame, player, command in ((252, 1, "82B"), (395, 2, "28B"), (680, 1, "82B"),
                                       (920, 2, "28B"), (1250, 2, "28B"), (2250, 2, "46B")):
            self.assertFalse(list(attempts(frame, controller)))
            sun.last = frame
            self.assertEqual([a[:4] for a in attempts(frame, controller)], [(player, frame, RIGHT, command)])
            self.assertFalse(list(attempts(frame+1, controller)))

    def test_sun_quan_return_records_only_active_leftward_casts(self):
        sun = NS(start=20, last=0, last_cast=None, launch=None, swoop=None, fire=130, chase=201)
        ctrl = NS(weapon_routes=NS(palace=NS(sun=sun)))
        for f, command, name, n in ((130, "41236B", "火弓阵", 15), (201, "46B", "猛龙出闸", 8)):
            for age in range(n):
                sun.last = f + age
                self.assertEqual(list(attempts(sun.last, ctrl)), [(2, f, LEFT, command, name, (1,))])
                self.assertFalse(list(attempts(sun.last + 1, ctrl)))
            sun.last = f + n
            self.assertFalse(list(attempts(sun.last, ctrl)))

    def test_bridge_slot_and_crowd_are_recorded_separately(self):
        self.ctrl.sweep.active = None
        self.ctrl.bridge = NS(last_poll=40, cast=NS(move="46B", seat=2, start=40, side=RIGHT, slot=30))
        self.ctrl.crowd = NS(frame=40, active=(40, RIGHT, 38), targets=(2,))
        self.s["players"][1] = dict(character_id=5, gauge_full=3)
        key = motion_key("46B", RIGHT, 0)
        rows = self.w.observe(40, self.s, self.ctrl, (key, key))
        self.assertEqual([(r["move"], r["slots"]) for r in rows], [("猛龙出闸", [3]), ("落雷术", [2])])
