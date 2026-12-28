"""Safety checks specific to the one-seat challenge."""

import unittest

if __package__:
    from .arena_panel import Panel, DRINK
    from .arena_short import scan, feature
    from .arena_pot import after_rider, repeat_water
    from .pgm import B, C, D
    from .test_live_tactics import scene, pack, throw
else:
    from arena_panel import Panel, DRINK
    from arena_short import scan, feature
    from arena_pot import after_rider, repeat_water
    from pgm import B, C, D
    from test_live_tactics import scene, pack, throw

SLOTS = (28,)


def fight(who=7, *, bars=0, amount=2):
    s, c, m = scene(throw.WATER, who)
    p = s["players"][1]
    p["gauge_full"] = bars
    pack(p, (throw.WATER, amount))
    s["enemies"][0]["is_boss"] = True
    m[28].update(world_x=440, mode=2)
    return s, c, m, p


def panel(s, c, m, p, action):
    k = feature(*scan(c, m, SLOTS), p)
    return Panel(p["character_id"], {k: action} if action else {})


class Water(unittest.TestCase):
    def test_both_drink_paths_use_the_same_safe_distance(self):
        for action in (None, DRINK):
            for attack in (False, True):
                for amount in (1, 2):
                    s, c, m, p = fight(amount=amount)
                    if attack:
                        m[28].update(world_x=313, mode=3)
                    pad = panel(s, c, m, p, action).decide(10, s, c, m, SLOTS)[0]
                    self.assertEqual(bool(pad & D), not attack and (bool(action) or amount > 1))

    def test_fallback_must_not_use_warning_window(self):
        for name in ("hit_lanes", "hit_labels", "edge_attacks"):
            s, c, m, p = fight()
            s[name] = [{"source": 28}]
            controller = panel(s, c, m, p, None)
            self.assertFalse(controller.decide(10, s, c, m, SLOTS)[0] & D)

    def test_before_use_loss_of_control_cancels_selection(self):
        for gap in ("identity", "skipped", "continuous"):
            s, c, m, p = fight()
            pack(p, (throw.GOLD, 1), (throw.WATER, 2))
            controller = panel(s, c, m, p, DRINK)
            self.assertEqual(controller.decide(10, s, c, m, SLOTS)[0], C)
            if gap == "identity":
                p["character_id"] = 0
                self.assertFalse(controller.decide(11, s, c, m, SLOTS)[0] & D)
                p["character_id"] = 7
            pack(p, (throw.GOLD, 1), (throw.WATER, 2), selected=2)
            m[28]["world_x"] -= 2
            if gap == "continuous":
                for f in range(11, 23):
                    self.assertFalse(controller.decide(f, s, c, m, SLOTS)[0] & D)
            f = {"identity": 12, "skipped": 40, "continuous": 23}[gap]
            pad = controller.decide(f, s, c, m, SLOTS)[0]
            self.assertEqual(bool(pad & D), gap == "continuous")

    def test_consumption_pending_is_never_pressed_twice(self):
        s, c, m, p = fight()
        controller = panel(s, c, m, p, DRINK)
        self.assertEqual(controller.decide(10, s, c, m, SLOTS)[0], D)
        self.assertEqual(controller.decide(15, s, c, m, SLOTS)[0], 0)
        p["gauge_full"] = 5
        pack(p, (throw.WATER, 1))
        self.assertFalse(controller.decide(16, s, c, m, SLOTS)[0] & D)
        self.assertTrue(controller.drink.success)

    def test_only_bonus_pair_can_take_a_third_and_keeps_two_spares(self):
        for role in (40, 46):
            foes = [(42, 101), (role, 260)]
            for order in (foes, foes[::-1]):
                self.assertTrue(repeat_water(2, 10, 3, order))
                self.assertTrue(repeat_water(1, 5, 2, order))
                for n, paid, count in ((2, 9, 5), (2, 10, 2), (3, 15, 7), (0, 10, 4), (2, 14, 10)):
                    self.assertFalse(repeat_water(n, paid, count, order))
        for pair in ([(44, 705)], [(37, 450), (43, 860)], [(40, 180), (42, 180)], [(42, 660)]):
            self.assertFalse(repeat_water(2, 14, 6, pair))

    def test_second_drink_for_two_living_opponents_requires_verified_stock(self):
        for one, two, threshold, supply in ((31, 39, 600, 2), (44, 23, 440, 4)):
            alive = [(one, 220), (two, threshold - 219)]
            for foes in (alive, alive[::-1]):
                self.assertTrue(repeat_water(1, 5, supply, foes))
                self.assertFalse(repeat_water(1, 4, supply, foes))
                self.assertFalse(repeat_water(1, 5, supply - 1, foes))
                self.assertFalse(repeat_water(2, 10, 7, foes))
            self.assertFalse(repeat_water(1, 5, 7, [(one, 220), (two, threshold - 220)]))
            self.assertFalse(repeat_water(1, 5, 7, [(one, 0), (two, 880)]))

    def test_hard_pair_risk_cancels_before_the_item_button(self):
        from types import SimpleNamespace

        for issue in ("pass", "alert", "lost", "changed", "close"):
            s, c, m, p = fight(amount=4)
            c[28].update(role=44, form=44, hp=310)
            c[29] = dict(c[28], role=23, form=23, hp=364)
            m[29] = dict(m[28], world_x=480)
            q = Panel(7)
            q.drink = SimpleNamespace(success=True, finished=1, poll=lambda *a: None)
            q.expense = 5
            q.drinks = 1
            pack(p, (throw.GOLD, 1), (throw.WATER, 4))
            slots = (28, 29)
            k = feature(*scan(c, m, slots), p)
            q.choices[k] = DRINK
            self.assertEqual(q.decide(510, s, c, m, slots)[0], C)
            pack(p, (throw.GOLD, 1), (throw.WATER, 4), selected=2)
            if issue == "lost":
                c[29]["hp"] = 0
            if issue == "alert":
                s["hit_labels"] = [{"slot": 1}]
            if issue == "changed":
                c[29].update(role=24, form=24)
            if issue == "close":
                c[29]["hp"] = 120
            sent = sum(bool(q.decide(f, s, c, m, slots)[0] & D) for f in range(511, 530))
            self.assertEqual(sent, int(issue == "pass"), issue)

    def test_bonus_only_with_a_confirmed_retired_rider(self):
        for boss in (40, 46):
            for first, second in ((28, 29), (29, 28)):

                def see(role, hp):
                    return dict(role=role, form=role, hp=hp)

                for former in (42, 45):
                    c = {first: see(boss, 380), second: see(former, 0)}
                    self.assertEqual(after_rider(c, (28, 29)), (first,))
                for fault in (
                    None,
                    see(42, 1),
                    see(37, 0),
                    see(45, None),
                    see(45, False),
                    dict(role=42, form=44, hp=0),
                ):
                    c = {first: see(boss, 380)}
                    if fault:
                        c[second] = fault
                    self.assertFalse(after_rider(c, (28, 29)))
                for live in (
                    see(boss, 360),
                    see(22, 704),
                    see(boss, None),
                    dict(role=boss, form=3, hp=510),
                ):
                    self.assertFalse(after_rider({first: live, second: see(42, 0)}, (28, 29)))
                self.assertFalse(after_rider({first: see(boss, 390)}, (first,)))
            self.assertTrue(repeat_water(2, 10, 3, [(boss, 361)], survivor=True))
            self.assertTrue(repeat_water(1, 5, 3, [(boss, 361)], survivor=True))
            for n, paid, q, h in (
                (2, 9, 6, 500),
                (2, 10, 2, 361),
                (2, 11, 3, 360),
                (1, 4, 3, 704),
                (3, 14, 5, 580),
            ):
                self.assertFalse(repeat_water(n, paid, q, [(boss, h)], survivor=True))

    def test_after_rider_requires_new_safe_evidence_before_pressing_d(self):
        from types import SimpleNamespace

        for fault in ("ok", "warn", "back", "busy", "lost", "posture", "recent", "reserve", "added"):
            s, c, m, p = fight(amount=3)
            c[28].update(role=40, form=40, hp=562)
            c[29] = dict(role=42, form=42, hp=0)
            m[29] = dict(m[28], mode=8)
            if fault == "reserve":
                pack(p, (throw.WATER, 2))
            if fault == "added":
                c[30] = dict(role=23, form=23, hp=100)
                m[30] = dict(m[28])
            ctl = panel(s, c, m, p, DRINK)
            ctl.expense = 10
            ctl.drinks = 2
            ctl.drink = SimpleNamespace(
                success=True, finished=19 if fault == "recent" else 2, poll=lambda *a: None
            )
            if fault == "warn":
                s["edge_attacks"] = [{"slot": 1}]
            if fault == "back":
                c[29]["hp"] = 10
            if fault == "busy":
                m[28].update(world_x=308, mode=3)
            if fault == "lost":
                del c[29]
            if fault == "posture":
                m[36]["vertical_offset"] = -5
            k = ctl.decide(154, s, c, m, (28, 29))[0]
            self.assertEqual(bool(k & D), fault == "ok", fault)
            if k & D:
                self.assertFalse(ctl.decide(155, s, c, m, (28, 29))[0] & D)

    def test_rider_remains_out_through_wheel_selection(self):
        from types import SimpleNamespace

        for fault in ("ok", "return", "lost", "warn"):
            s, c, m, p = fight(amount=3)
            c[28].update(role=46, form=46, hp=445)
            c[29] = dict(role=45, form=45, hp=0)
            m[29] = dict(m[28], mode=8)
            pack(p, (throw.GOLD, 1), (throw.WATER, 3))
            ctl = panel(s, c, m, p, DRINK)
            ctl.expense = 11
            ctl.drinks = 2
            ctl.drink = SimpleNamespace(success=True, finished=1, poll=lambda *a: None)
            self.assertEqual(ctl.decide(156, s, c, m, (28, 29))[0], C)
            pack(p, (throw.GOLD, 1), (throw.WATER, 3), selected=2)
            if fault == "return":
                c[29]["hp"] = 1
            if fault == "lost":
                del c[29]
            if fault == "warn":
                s["hit_lanes"] = [{"slot": 1}]
            for j in range(157, 169):
                key, _ = ctl.decide(j, s, c, m, (28, 29))
                self.assertFalse(key & D)
                if ctl.drink.finished is not None:
                    break
            if fault == "ok":
                self.assertEqual(ctl.decide(169, s, c, m, (28, 29))[0], D)
            else:
                self.assertIsNone(ctl.drink.pressed)
                self.assertIsNotNone(ctl.drink.finished)


class BlockWheel(unittest.TestCase):
    def after_block(self, following, *, stuck=False, interrupted=False):
        s, c, m, p = fight(who=11, bars=2)
        controller = panel(s, c, m, p, "挡")
        self.assertTrue(controller.decide(10, s, c, m, SLOTS)[0] & C)
        s["pause_combat"] = True
        p.update(panel_closed=False, open_panel="items")
        f = 11
        while controller.active:
            controller.decide(f, s, c, m, SLOTS)
            f += 1
        m[36]["world_x"] += 91
        k = feature(*scan(c, m, SLOTS), p)
        if following:
            controller.choices[k] = following
        if interrupted:
            f += 1
        pad = controller.decide(f, s, c, m, SLOTS)[0]
        if pad:
            self.assertFalse(pad & (B | C | D))
            if not stuck:
                p.update(panel_closed=True, open_panel=None)
                s["pause_combat"] = False
            for n in range(1, 5):
                controller.decide(f + n, s, c, m, SLOTS)
            self.assertEqual(bool(controller.active), not stuck)
        return pad

    def test_one_plain_attack_can_close_an_observed_guard_wheel(self):
        for follow in ("连打", "点按"):
            for stuck in (True, False):
                self.assertTrue(self.after_block(follow, stuck=stuck))

    def test_no_burst_jump_bare_direction_or_item_after_a_block(self):
        for move in (None, "28B", "上", "下", "进", "退", "跳攻", "蹲避", "突围", DRINK):
            self.assertEqual(self.after_block(move), 0)
        self.assertEqual(self.after_block("连打", interrupted=True), 0)

    def test_previously_confirmed_short_moves_can_follow_a_guard(self):
        for move in ("挡", "快挑", "快刺", "起手", "28A", "236A", "拉齐"):
            s, c, m, p = fight(who=11, bars=2)
            controller = panel(s, c, m, p, "挡")
            controller.decide(10, s, c, m, SLOTS)
            s["pause_combat"] = True
            p.update(panel_closed=False, open_panel="items")
            for f in range(11, 27):
                controller.decide(f, s, c, m, SLOTS)
            m[36]["world_x"] += 91
            k = feature(*scan(c, m, SLOTS), p)
            controller.choices[k] = move
            first = controller.decide(27, s, c, m, SLOTS)
            self.assertEqual(first[1], "应对 " + move)
            self.assertFalse(any(q & (D | B) for q in (first[0], *controller.active)))
            self.assertEqual(controller.tally, 2)

    def test_leave_an_unowned_menu_alone(self):
        s, c, m, p = fight(who=11, bars=2)
        p.update(open_panel="items", panel_closed=False)
        self.assertEqual(panel(s, c, m, p, "连打").decide(10, s, c, m, SLOTS)[0], 0)


class ExitWindow(unittest.TestCase):
    def check_case(self, next_move, fault=""):
        s, c, m, p = fight(who=15, bars=1)
        s.update(chapter_signal=8, position_suspended=True, pause_combat=True, transition=None, prompt=None)
        p.update(position_valid=False, panel_closed=True, open_panel=None, form_hint=None)
        slots = (28, 29)
        c[29] = dict(c[28])
        m[29] = dict(m[28])
        c[28].update(hp=0, form=44, role=44)
        c[29].update(hp=579, form=23, role=23)
        c[36].update(role=17, form=17, hp=102)
        m[36].update(mode=2, world_x=844, world_y=247, vertical_offset=0)
        m[29].update(mode=2, world_x=494, world_y=182, vertical_offset=0)
        if fault == "other":
            s["players"][2] = dict(p, character_id=2)
        if fault == "scene":
            s["chapter_signal"] = 2
        if fault == "prompt":
            s["prompt"] = "选路"
        if fault == "transition":
            s["transition"] = "chapter_end"
        if fault == "unseen":
            s["position_suspended"] = False
        if fault == "alive":
            c[28]["hp"] = 23
        if fault == "unreadable":
            c[28].pop("hp")
        if fault == "foreign":
            p["form_hint"] = "alternate"
        k = feature(*scan(c, m, slots), p)
        runner = Panel(15, {k: "挡"})
        runner.decide(100, s, c, m, slots)
        for f in range(101, 117):
            if f == 107 and fault != "late":
                p.update(open_panel="items", panel_closed=False)
            runner.decide(f, s, c, m, slots)
        m[36]["world_x"] = 820
        p.update(open_panel="items", panel_closed=False)
        runner.choices[feature(*scan(c, m, slots), p)] = next_move
        pad, why = runner.decide(118 if fault == "gap" else 117, s, c, m, slots)
        return (pad, *runner.active), why

    def test_close_after_first_of_two_opponents_leaves(self):
        pads, why = self.check_case("冲撞")
        self.assertEqual(why, "应对 冲撞")
        self.assertTrue(pads[0])
        self.assertFalse(any(v & (B | D) for v in pads))

    def test_no_inference_from_an_unrelated_pause(self):
        for defect in (
            "other",
            "scene",
            "prompt",
            "transition",
            "unseen",
            "alive",
            "unreadable",
            "foreign",
            "late",
            "gap",
        ):
            with self.subTest(defect=defect):
                self.assertFalse(any(self.check_case("冲撞", defect)[0]))

    def test_no_burst_item_or_plain_navigation_in_guard_wheel(self):
        for follow in ("上进", "28B", "跳攻", DRINK):
            self.assertFalse(any(self.check_case(follow)[0]))


class Special(unittest.TestCase):
    def test_before_first_b_rechecks_live_health_and_meter(self):
        for hero in (0, 3, 4, 7):
            for event in ("down", "hurt", "empty", "gone", "steady"):
                s, c, m, p = fight(hero, bars=1)
                controller = panel(s, c, m, p, "28B")
                self.assertFalse(controller.decide(10, s, c, m, SLOTS)[0] & B)
                if event == "hurt":
                    c[36]["hp"] -= 8
                if event == "down":
                    m[36]["mode"] = 8
                if event == "empty":
                    p["gauge_full"] = 0
                if event == "gone":
                    c[28]["hp"] = 0
                pressed = False
                for f in range(11, 20):
                    if not controller.active:
                        break
                    pad = controller.decide(f, s, c, m, SLOTS)[0]
                    if pad & B:
                        pressed = True
                self.assertEqual(pressed, event == "steady", (hero, event))

    def test_ma_chao_air_spear_must_still_be_airborne_at_the_button(self):
        # Down and diagonal were already sent. Landing on the next tick cancels B.
        for hero in (4, 13):
            for mode, z, expected in (
                (6, 0, False),
                (2, 0, False),
                (8, -7, False),
                (6, -7, True),
                (3, -7, True),
            ):
                s, c, m, p = fight(hero, bars=3)
                p["weapon_id_hint"] = "0x0249"
                m[36].update(mode=6, vertical_offset=-36)
                controller = panel(s, c, m, p, "236B")
                for offset, height in enumerate((-36, -31, -26, -21, -14, -7)):
                    m[36]["vertical_offset"] = height
                    key, _ = controller.decide(100 + offset, s, c, m, SLOTS)
                    self.assertTrue(key and not key & B)
                self.assertTrue(controller.active)
                m[36].update(mode=mode, vertical_offset=z)
                key, _ = controller.decide(106, s, c, m, SLOTS)
                self.assertEqual(bool(key & B), expected, (hero, mode, z))
                if not expected:
                    self.assertFalse(key)
                    self.assertFalse(controller.active)

    def test_spear_tracks_the_portrait_not_the_combat_role(self):
        for hero in (4, 13):
            for fault in ("weapon", "identity", "meter", "ambiguous_icon"):
                s, c, m, p = fight(hero, bars=1)
                p["weapon_id_hint"] = "0x0249"
                m[36].update(mode=6, vertical_offset=-43)
                controller = panel(s, c, m, p, "236B")
                for f in range(6):
                    key, _ = controller.decide(f, s, c, m, SLOTS)
                    self.assertTrue(key and not key & B)
                if fault == "weapon":
                    p["weapon_id_hint"] = "0x024A"
                if fault == "identity":
                    p["character_id"] = 15
                if fault == "meter":
                    p["gauge_full"] = 0
                if fault == "ambiguous_icon":
                    p["weapon_id_hint"] = None
                key, _ = controller.decide(6, s, c, m, SLOTS)
                self.assertEqual(bool(key & B), fault == "ambiguous_icon", (hero, fault))
                if fault != "ambiguous_icon":
                    self.assertFalse(controller.active)

    def test_missing_icon_is_not_a_known_ban(self):
        s, c, m, p = fight(14, bars=1)
        p["weapon_id_hint"] = "0x024D"
        controller = panel(s, c, m, p, "28B")
        controller.decide(10, s, c, m, SLOTS)
        p["weapon_id_hint"] = None
        held = 0
        for f in range(11, 20):
            if not controller.active:
                break
            pad = controller.decide(f, s, c, m, SLOTS)[0]
            if pad & B:
                held += 1
                p["gauge_full"] = 0
        self.assertGreaterEqual(held, 1)
