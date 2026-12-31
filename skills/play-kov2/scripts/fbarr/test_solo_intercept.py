"""The default route, other difficulties and other seats own their own choices."""
import unittest
if __package__:
    from . import live_solo, live_throw as throw, solo_intercept as check
    from .test_live_chain import foot, scene
    from .test_live_tactics import pack, scene as supply_scene
else:
    import live_solo
    import live_throw as throw
    import solo_intercept as check
    from test_live_chain import foot, scene
    from test_live_tactics import pack, scene as supply_scene


def encounter(role=5, gap=117):
    s, c, m, p, e = scene(role, gap=gap, target=32)
    p.update(gauge_full=2, panel_closed=True, open_panel=None)
    s.update(chapter=3, chapter_signal=3, phase_byte=1, section_signal=4,
             boss=dict(name="张郃", slot=1, hp_pixels=422))
    e.update(is_boss=True)
    return s, c, m, p, e


class BridgeFight(unittest.TestCase):
    def test_lone_hero_does_not_trade_the_meal_for_a_single_smoke_target(self):
        s, c, m = supply_scene(throw.SMOKE, 14)
        s.update(chapter=3, chapter_signal=3, phase_byte=1, section_signal=2,
                 drops=[dict(kind="food", center_x=127, lane_y=145, observed_heal_pixels=24)])
        pack(s["players"][1], (throw.SMOKE, 4))
        c[28].update(role=53, form=53, hp=55)
        for slot, gap in ((2, 240), (3, 262)):
            s["enemies"].append(dict(slot=slot))
            m[27+slot] = dict(m[28], world_x=133+gap)
            c[27+slot] = c[28].copy()

        def smoke(cls):
            pilot = cls(mission=True)
            pilot.items.terrain = {1: dict(ripple_frames=0, terrain="dry")}
            return [aim for aim in pilot._options(100, s, c, m, {1}) if aim.code == throw.SMOKE]

        self.assertEqual(len(smoke(check.Tactics)[0].slots), 1)
        self.assertFalse(smoke(check.SoloTactics))
        m[29]["world_x"] = 275
        self.assertEqual(len(smoke(check.SoloTactics)[0].slots), 2)
        c[30]["hp"] = 0
        self.assertFalse(smoke(check.SoloTactics))

    def test_solo_bomb_recovery_leaves_the_hero_exposed_to_sun_quan(self):
        s, c, m = supply_scene(throw.FIRE, 14)
        s.update(chapter=5, chapter_signal=7, phase_byte=3, section_signal=6,
                 boss=dict(name="孙权", slot=1, hp_pixels=764, hp_width=1408))
        s["enemies"][0].update(is_boss=True)
        c[28].update(role=9, form=9, hp=764, fire64=74)
        m[28]["world_x"] = 311
        p = s["players"][1]

        def bomb(cls):
            pilot = cls(mission=True)
            pilot.items.terrain = {1: dict(ripple_frames=0, terrain="dry")}
            return [aim for aim in pilot._options(110, s, c, m, {1}) if aim.code == throw.FIRE]

        pack(p, (throw.LOTUS, 2), (throw.FIRE, 2))
        self.assertTrue(bomb(check.Tactics))
        self.assertFalse(bomb(check.SoloTactics))
        pack(p, (throw.LOTUS, 2), (throw.FIRE, 2), selected=2)
        self.assertFalse(bomb(check.SoloTactics))
        self.assertTrue(bomb(check.Tactics))

    def test_verified_enemies_only(self):
        for why in ("good", "wrong_scene", "prompt", "other_seat", "other_role", "dead", "wrong_foe", "changed"):
            s, c, m, p, e = encounter()
            if why == "wrong_scene":
                s["phase_byte"] = 6
            if why == "prompt":
                s["prompt"] = "dialogue"
            if why == "other_seat":
                s["players"][2] = p.copy()
            if why == "other_role":
                p["character_id"] = 7
            if why == "dead":
                c[28]["hp"] = 0
            if why == "wrong_foe":
                c[28].update(role=56, form=56)
            if why == "changed":
                c[36]["form"] = 8
            self.assertEqual(check.eligible(s, c), why == "good", why)

    def test_exact_advice_training_or_nonautomatic_stays_in_charge(self):
        for mode, goal, uses, training in (("N", "auto", 0, False), ("N", "auto", 1, False),
                                            ("R", "auto", 0, False), ("N", "damage", 0, False),
                                            ("N", "auto", 0, True)):
            s, c, m, p, e = encounter()
            ai = live_solo.Pilot(goal, mode=mode)
            ai.counsel.uses, ai.counsel.training = uses, training
            ai.decide(2, s, c, m)
            self.assertEqual(ai.tactics.bridge_fight, not uses and not training and goal == "auto" and mode == "N")

    def test_lightning_needs_a_good_line_and_reserves_the_last_bar_if_healthy(self):
        s, c, m, p, e = encounter()
        def valid(dx=180, dy=10):
            return check.can_cast(s, p, c, m, 28, dx, dy)
        self.assertTrue(valid())
        self.assertFalse(valid(-120))
        self.assertFalse(valid(dy=15))
        self.assertFalse(valid(197))
        m[28]["vertical_offset"] = -8
        self.assertFalse(valid())
        m[28]["vertical_offset"] = 0
        p["gauge_full"] = 1
        self.assertFalse(valid())
        c[36]["hp"] = 18
        self.assertTrue(valid())
        c[28]["hp"] = 51
        self.assertFalse(valid())

    def test_finish_needs_a_real_meng_huo_and_no_live_zhang_he(self):
        s, c, m, p, e = encounter()
        c[30] = dict(role=41, form=41, hp=41)
        m[30] = foot(233)
        p["gauge_full"] = 1
        self.assertFalse(check.can_cast(s, p, c, m, 30, 63, 0))
        c[28]["hp"] = 0
        self.assertTrue(check.can_cast(s, p, c, m, 30, 63, 0))
        c[30]["hp"] = 1
        self.assertFalse(check.can_cast(s, p, c, m, 30, 63, 0))

    def test_single_target_spear_never_casts_through_a_soldier(self):
        for condition in ("clear", "intervening", "far", "sword", "cooldown", "unverified"):
            s, c, m, p, e = encounter(13)
            p["gauge_full"] = 1
            targets = [e]
            ai = live_solo.Pilot()
            ai.tactics.bridge_fight = True
            if condition == "intervening":
                c[29], m[29] = dict(role=56, form=56, hp=18), foot(208)
                targets.append(dict(e, slot=2, center_x=208, is_boss=False))
            if condition == "far":
                m[28]["world_x"] += 12
            if condition == "sword":
                p["weapon_id_hint"] = "0x024C"
            if condition == "cooldown":
                ai.next_cast = 95
            if condition == "unverified":
                s["boss"] = None
            attack = ai._meter(11, s, p, c, m, e, targets)
            if condition == "clear":
                self.assertEqual(attack[1], "46B")
                c[36]["hp"] -= 1
                self.assertEqual(ai._meter(12, s, p, c, m, e, targets)[0], 0)
                self.assertIsNone(ai.cast)
            else:
                self.assertIsNone(attack, condition)

    def test_reserve_against_a_passive_target_when_there_is_no_extra_life(self):
        s, c, m, p, e = encounter(13)
        p.update(lives_with_current=1, gauge_full=1)
        self.assertFalse(check.can_cast(s, p, c, m, 28, 45, 0))
        m[28]["mode"] = 6
        self.assertTrue(check.can_cast(s, p, c, m, 28, 45, 0))
        m[28]["mode"] = 2
        c[36]["hp"] = 19
        self.assertTrue(check.can_cast(s, p, c, m, 28, 45, 0))
        s, c, m, p, e = encounter(5)
        m[28]["mode"] = 6
        self.assertFalse(check.can_cast(s, p, c, m, 28, 45, 0))

    def test_safe_self_refill_only_once_from_a_complete_inventory(self):
        for why in ("clear", "nearby", "earlier", "bad_bag", "closed", "meter", "no_menu", "not_ready", "goal"):
            s, c, m, p, e = encounter(5, gap=155)
            t = check.SoloTactics(mission=True)
            t.bridge_fight = why != "goal"
            pack(p, (throw.WATER, 1))
            p.update(gauge_full=1 if why == "meter" else 0, lives_with_current=2 if why == "earlier" else 1)
            if why == "bad_bag":
                p["inventory_slot_count"] = 3
            if why == "closed":
                p["panel_closed"] = False
            if why == "nearby":
                m[28]["world_x"] -= 60
            if why == "no_menu":
                p["hud_item_id"] = None
            if why == "not_ready":
                t.items.wait[1, throw.WATER] = 151
            options = list(t._options(150, s, c, m, {1}, allow_menu=False))
            use = [a for a in options if a.code == throw.WATER]
            self.assertEqual(len(use), int(why == "clear"), why)
            if use:
                self.assertFalse(use[0].give)
