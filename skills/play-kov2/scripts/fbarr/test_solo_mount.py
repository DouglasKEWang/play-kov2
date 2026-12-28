"""A single tiger token in the second elephant wave. Both sides can be role 42."""
import unittest

if __package__:
    from . import reactions, solo_counsel, solo_mount as mount
    from .pgm import A, B, C, D, DOWN, LEFT, UP
    from .test_live_chain import scene
else:
    import reactions
    import solo_counsel
    import solo_mount as mount
    from pgm import A, B, C, D, DOWN, LEFT, UP
    from test_live_chain import scene


def second_wave(role=14):
    s, c, m, p, _ = scene(role, target=42)
    p.update(weapon_id_hint="0x0246", gauge_full=1, panel_closed=True,
             hud_item_id=mount.TIGER, hud_item_count=1, selected_slot=1,
             inventory_slot_count=1, item_candidates=[dict(slot=1, id=mount.TIGER, count=1)])
    s.update(chapter=6, chapter_signal=6, phase_byte=0, section_signal=2,
             timer_hint=63, boss=dict(name="孟优", hp_pixels=603, slot=1), pause_combat=False)
    c[36]["hp"], c[28]["hp"] = 72, 603
    return s, c, m, p


class CaoRen(unittest.TestCase):
    def opening(self):
        s, c, m, p = second_wave(9)
        p.update(character_id=8, form_hint="曹仁", lives_with_current=2)
        c[36]["role"] = 26
        s.update(timer_hint=81, section_signal=1)
        m[28].update(world_x=m[36]["world_x"]+45, world_y=m[36]["world_y"]-5, mode=2)
        return s, c, m, p

    def test_use_a_then_require_contact_before_the_next_press(self):
        s, c, m, p = self.opening()
        opt = mount.CaoRenOpener()
        self.assertIsNone(opt.decide(0, s, c, m, expert=False))
        s["timer_hint"] = 53
        for hit in (True, False):
            opt = mount.CaoRenOpener()
            c[28]["hp"] = s["boss"]["hp_pixels"] = 603
            self.assertNotEqual(opt.decide(0, s, c, m, expert=False)[0], A)
            opt.decide(1, s, c, m, expert=False)
            self.assertEqual(opt.decide(2, s, c, m, expert=False)[0], A)
            if hit:
                c[28]["hp"] = 592
            for f in range(3, 9):
                self.assertIsNotNone(opt.decide(f, s, c, m, expert=False))
            s["boss"]["hp_pixels"] = 592 if hit else 603
            self.assertEqual(opt.decide(9, s, c, m, expert=False) is not None, hit)

    def test_change_of_target_or_damage_stops_the_short_sequence(self):
        for which, patch in (("s", dict(position_suspended=True)), ("me", dict(hp=31)),
                             ("foe", dict(role=45)), ("panel", dict(slot=2)),
                             ("panel", dict(hp_pixels=604)), ("body", dict(mode=8))):
            opt = mount.CaoRenOpener()
            s, c, m, p = self.opening()
            self.assertIsNotNone(opt.decide(1, s, c, m, expert=True))
            dict(s=s, me=c[36], foe=c[28], panel=s["boss"], body=m[36])[which].update(patch)
            self.assertIsNone(opt.decide(2, s, c, m, expert=True))
            self.assertIsNone(opt.decide(3, s, c, m, expert=True))

    def test_maximum_three_presses_and_no_rearming_on_hud_flash(self):
        s, c, m, p = self.opening()
        guard = mount.Mount()
        guard.expert = True
        for f in range(27):
            if f in (6, 15, 24):
                c[28]["hp"] -= 11
                s["boss"]["hp_pixels"] -= 11
            key, label = guard.decide(f, s, c, m)
            if f in (2, 11, 20):
                self.assertEqual((key, label), (A, "曹仁贴身普通攻击"))
        p["form_hint"] = "夏侯惇"
        guard.decide(27, s, c, m)
        p["form_hint"] = "曹仁"
        self.assertEqual(guard.decide(28, s, c, m)[1], "降将上天下地")


class WaterTactic(unittest.TestCase):
    def away(self):
        s, c, m, p = second_wave(20)
        s["timer_hint"] = 46
        p.update(weapon_id_hint="0x0254", gauge_full=0, character_id=17,
                 hud_item_id=mount.WATER_TACTIC, item_candidates=[
                     dict(slot=1, id=mount.WATER_TACTIC, count=1)])
        m[28].update(mode=3, world_x=m[36]["world_x"]+207, world_y=m[36]["world_y"]-12)
        guard = mount.WaterTactic()
        self.assertIsNone(guard.decide(2, s, c, m))
        m[28]["world_x"] += 55
        return guard, s, c, m, p

    def test_outgoing_charge_uses_one_confirmed_water_tactic(self):
        guard, s, c, m, p = self.away()
        self.assertEqual(guard.decide(3, s, c, m)[0], D)
        self.assertIsNone(guard.decide(4, s, c, m))

    def test_keep_water_for_a_safe_window(self):
        for which, patch in (("p", dict(character_id=8)), ("p", dict(weapon_id_hint="0x0255")),
                             ("p", dict(gauge_full=1)), ("p", dict(inventory_slot_count=2)),
                             ("s", dict(section_signal=3)), ("s", dict(phase_byte=4)),
                             ("s", dict(timer_hint=7)), ("target", dict(mode=2)),
                             ("target", dict(vertical_offset=-5)), ("panel", dict(slot=None)),
                             ("panel", dict(hp_pixels=570))):
            with self.subTest(which=which, patch=patch):
                guard, s, c, m, p = self.away()
                dict(s=s, p=p, target=m[28], panel=s["boss"])[which].update(patch)
                self.assertIsNone(guard.decide(3, s, c, m))
        for code in mount.SEALS:
            guard, s, c, m, p = self.away()
            p["inventory_slot_count"] = 2
            p["item_candidates"].append(dict(slot=2, id=code, count=1))
            self.assertIsNone(guard.decide(3, s, c, m))
        guard, s, c, m, p = self.away()
        self.assertIsNone(guard.decide(4, s, c, m))

    def test_retry_only_while_the_guard_remains_airborne(self):
        guard, s, c, m, p = self.away()
        p["hud_item_id"] = mount.TIGER
        c[29] = dict(hp=43, role=48)
        m[29] = dict(m[36], mode=8, vertical_offset=-95)
        self.assertEqual(guard.decide(3, s, c, m)[0], C)
        s["boss"]["slot"] = None
        s["edge_attacks"] = [dict(slot=2), dict(slot=1)]
        p.update(open_panel="items", panel_closed=False)
        self.assertEqual(guard.decide(4, s, c, m)[0], 0)
        m[29].update(mode=2, vertical_offset=0)
        self.assertEqual(guard.decide(5, s, c, m)[0], C)
        self.assertIsNone(guard.decide(6, s, c, m))


class TigerToken(unittest.TestCase):
    def summon(self):
        s, c, m, p = second_wave()
        guard = mount.Mount()
        self.assertEqual(guard.decide(0, s, c, m)[0], D)
        p.update(hud_item_id=None, item_candidates=[], form_hint="骑象孟优")
        c[36]["role"] = 42
        return guard, s, c, m, p

    def test_spear_after_seals_expire_checks_both_identities(self):
        for role in (9, 20):
            s, c, m, p = second_wave(role)
            p.update(weapon_id_hint="0x0254", gauge_full=0)
            m[28].update(mode=2, world_x=m[36]["world_x"]-92, world_y=m[36]["world_y"]-26)
            guard = mount.Mount()
            self.assertIsNone(mount._tiger_target(s, c, m))
            guard.expert = True
            self.assertEqual(guard.decide(0, s, c, m)[0], D)
            p.update(hud_item_id=None, item_candidates=[], form_hint="骑象孟优")
            c[36]["role"] = 42
            m[28].update(world_y=m[36]["world_y"]-6)
            self.assertEqual(guard.decide(1, s, c, m)[0], DOWN)
            self.assertEqual(guard.decide(2, s, c, m)[1], "降将地动山摇")

    def test_spear_rechecks_threats_before_using_the_token(self):
        for change in ("close", "far", "attack", "badge", "wrong", "foe", "seal", "absent"):
            with self.subTest(change=change):
                s, c, m, p = second_wave(9)
                p.update(weapon_id_hint="0x0254", gauge_full=0)
                m[28].update(world_x=m[36]["world_x"]-92, world_y=m[36]["world_y"]-26)
                if change == "close":
                    m[28]["world_y"] = m[36]["world_y"]
                if change == "far":
                    m[28]["world_x"] += 280
                if change == "attack":
                    m[28]["mode"] = 6
                if change == "badge":
                    p["form_hint"] = "曹仁"
                if change == "wrong":
                    p["character_id"] = 17
                if change == "foe":
                    c[28]["form"] = 9
                if change == "seal":
                    p["item_candidates"].append(dict(id=mount.items.XIAHOU_SEAL, count=1, slot=2))
                if change == "absent":
                    m[28].pop("world_y")
                self.assertIsNone(mount._tiger_target(s, c, m, expert=True))

    def test_spear_wrong_lane_or_moving_officer_does_not_start_selection(self):
        for role, dx, dy, mode, ok in (
                (20, 133, -12, 2, True), (20, 133, -12, 3, False),
                (9, 133, -12, 2, False), (9, 72, 28, 3, True), (9, 72, 14, 3, False)):
            s, c, m, p = second_wave(role)
            s.update(section_signal=1, timer_hint=73)
            c[28]["hp"] = s["boss"]["hp_pixels"] = 323
            p.update(weapon_id_hint="0x0254", gauge_full=0)
            m[28].update(mode=mode, world_x=m[36]["world_x"]+dx, world_y=m[36]["world_y"]+dy)
            self.assertEqual(mount._tiger_target(s, c, m, expert=True), 28 if ok else None)
            p["gauge_full"] = 1
            self.assertIsNone(mount._tiger_target(s, c, m, expert=True))
            p["gauge_full"] = 0
            s["edge_attacks"] = [{"slot": 2}]
            self.assertIsNone(mount._tiger_target(s, c, m, expert=True))

    def test_mounted_spear_rechecks_after_opening_the_wheel(self):
        for reason in ("same_lane", "lost_hp", "another_body", "out_of_time", "bad_bar"):
            s, c, m, p = second_wave(20)
            p.update(weapon_id_hint="0x0254", gauge_full=0, hud_item_id=None)
            m[28].update(world_x=m[36]["world_x"]+133, world_y=m[36]["world_y"]-12, mode=2)
            guard = mount.Mount()
            guard.expert = True
            self.assertEqual(guard.decide(0, s, c, m)[0], C)
            for f in range(1, 13):
                self.assertEqual(guard.decide(f, s, c, m)[0], 0)
            p.update(hud_item_id=mount.TIGER)
            if reason == "same_lane":
                m[28]["world_x"] = m[36]["world_x"]+80
            if reason == "lost_hp":
                c[36]["hp"] -= 2
            if reason == "another_body":
                c[28]["role"] = 45
            if reason == "out_of_time":
                s["timer_hint"] = 8
            if reason == "bad_bar":
                s["boss"]["hp_pixels"] -= 1
            action = guard.decide(13, s, c, m)
            self.assertFalse(action and action[0] & D, reason)
            self.assertIsNone(guard.summoned)

    def test_expert_does_not_spend_the_token_on_other_weapons_or_in_a_party(self):
        for role in (9, 20):
            s, c, m, p = second_wave(role)
            p.update(weapon_id_hint="0x0255", gauge_full=0)
            m[28].update(world_x=m[36]["world_x"]-92, world_y=m[36]["world_y"]-26, mode=2)
            self.assertIsNone(mount._tiger_target(s, c, m, expert=True))
            p["weapon_id_hint"] = "0x0254"
            s["players"][2] = dict(p)
            self.assertIsNone(mount._tiger_target(s, c, m, expert=True))

    def test_wounded_archer_only_after_a_short_lane_change_with_a_spare_life(self):
        for stocks in (1, 2):
            for hp in (0, 18, 40, 41, *range(42, 56)):
                with self.subTest(stocks=stocks, hp=hp):
                    s, c, m, p = second_wave()
                    c[36]["hp"], p["lives_with_current"] = hp, stocks
                    m[36].update(world_x=1373, world_y=214)
                    m[28].update(world_x=1331, world_y=185)
                    s["camera"]["x"] = 1152
                    action = mount.Mount().decide(0, s, c, m)
                    if hp >= 50 or stocks == 2 and hp >= 42:
                        self.assertEqual(action[0], D)
                    else:
                        self.assertIsNone(action)

    def test_wounded_archer_rechecks_the_gap(self):
        for dx, dy, ok in ((-33, -7, False), (-42, -25, True), (-42, -29, True),
                           (-41, -49, False), (315, -13, False), (94, 13, True),
                           (-94, 36, True), (-95, -25, False), (20, 12, False),
                           (40, 37, False)):
            with self.subTest(dx=dx, dy=dy):
                s, c, m, p = second_wave()
                c[36]["hp"], p["lives_with_current"] = 49, 2
                m[36].update(world_x=1373, world_y=214)
                m[28].update(world_x=1373+dx, world_y=214+dy)
                s["camera"]["x"] = 1152
                self.assertEqual(mount._tiger_target(s, c, m), 28 if ok else None)
                m[36].pop("world_y")
                self.assertIsNone(mount._tiger_target(s, c, m))

    def test_no_activation_if_the_elephant_has_entered_our_lane(self):
        s, c, m, p = second_wave()
        c[36]["hp"], p["lives_with_current"] = 49, 2
        m[36].update(world_x=1373, world_y=214)
        m[28].update(world_x=1331, world_y=185)
        s["camera"]["x"] = 1152
        p["hud_item_id"] = None
        guard = mount.Mount()
        self.assertEqual(guard.decide(0, s, c, m)[0], C)
        p["hud_item_id"] = mount.TIGER
        m[28]["world_y"] = 208
        action = guard.decide(14, s, c, m)
        self.assertFalse(action and action[0] & D)
        self.assertIsNone(guard.summoned)

    def test_a_visible_meng_you_is_never_the_player(self):
        for role in reactions.PLAYER_ROLES:
            with self.subTest(role=role):
                s, c, m, p = second_wave(role)
                self.assertIsNone(mount.ally(s, c[36]))
                self.assertIsNone(mount.ally(s, c[28]))
                action = mount.Mount().decide(0, s, c, m)
                if role == 14:
                    self.assertEqual(action[0], D)
                else:
                    self.assertIsNone(action)

    def test_hold_back_for_other_stages_missing_gear_and_an_unconfirmed_target(self):
        for part, change in (
                ("s", dict(section_signal=1)), ("s", dict(phase_byte=8)),
                ("s", dict(timer_hint=69)), ("s", dict(timer_hint=None)),
                ("s", dict(timer_hint=18)), ("s", dict(pause_combat=True)),
                ("s", dict(boss=None)), ("panel", dict(name="左慈")),
                ("panel", dict(slot=9)), ("panel", dict(slot=2)),
                ("panel", dict(hp_pixels=602)), ("actor", dict(hp=18)),
                ("actor", dict(form=3)), ("target", dict(role=45)),
                ("target", dict(form=45)), ("feet", dict(world_x=760)),
                ("p", dict(weapon_id_hint="0x0244")), ("p", dict(weapon_id_hint=None)),
                ("p", dict(character_id=3)), ("p", dict(lives_with_current=0)),
                ("p", dict(gauge_full=4)), ("p", dict(open_panel="items")),
                ("p", dict(item_candidates=[])), ("p", dict(position_valid=False))):
            with self.subTest(part=part, change=change):
                s, c, m, p = second_wave()
                dict(s=s, panel=s["boss"], actor=c[36], target=c[28],
                     feet=m[28], p=p)[part].update(change)
                self.assertIsNone(mount.Mount().decide(1, s, c, m))
        s, c, m, p = second_wave()
        c[28]["hp"] = s["boss"]["hp_pixels"] = 340
        self.assertIsNone(mount.Mount().decide(1, s, c, m))
        s, c, m, p = second_wave()
        s["players"][2] = dict(p)
        self.assertIsNone(mount.Mount().decide(1, s, c, m))

    def test_confirm_quantity_and_prefer_the_two_existing_recruits(self):
        for code in mount.SEALS:
            s, c, m, p = second_wave()
            p["item_candidates"].append(dict(slot=2, id=code, count=1))
            self.assertIsNone(mount._tiger_target(s, c, m))
            self.assertEqual(mount.Mount().decide(0, s, c, m)[0], C)
        s, c, m, p = second_wave()
        p["item_candidates"][0]["count"] = 0
        self.assertIsNone(mount.Mount().decide(0, s, c, m))
        for part in ("hp", "clock", "target"):
            with self.subTest(part=part):
                s, c, m, p = second_wave()
                p["hud_item_id"] = "0x022B"
                guard = mount.Mount()
                self.assertEqual(guard.decide(40, s, c, m)[0], C)
                p.update(open_panel="items", panel_closed=False)
                if part == "hp":
                    c[36]["hp"] -= 1
                elif part == "clock":
                    s["timer_hint"] = 0
                else:
                    c[28]["role"] = 45
                self.assertEqual(guard.decide(41, s, c, m)[0], C)
                self.assertIsNone(guard.ticket)

    def test_press_once_even_if_the_hud_keeps_the_previous_count(self):
        s, c, m, p = second_wave()
        guard = mount.Mount()
        self.assertEqual(guard.decide(1, s, c, m)[0], D)
        for f in range(2, 65):
            self.assertNotEqual((guard.decide(f, s, c, m) or (0,))[0], D)
        c[36]["role"] = 42
        self.assertEqual(guard.decide(65, s, c, m)[0], 0)

    def test_stomp_survives_its_own_one_pixel_movement(self):
        guard, s, c, m, p = self.summon()
        m[28].update(world_x=m[36]["world_x"] - 112, world_y=m[36]["world_y"] - 12)
        self.assertEqual(guard.decide(1, s, c, m)[0], DOWN)
        m[36]["world_y"] += 1
        self.assertEqual([guard.decide(f, s, c, m)[0] for f in range(2, 9)],
                         [DOWN]*3 + [UP | B]*4)
        self.assertEqual(guard.decide(9, s, c, m)[0], UP)
        self.assertEqual([solo_counsel.option("截击", i, LEFT, 42) for i in range(8)],
                         [DOWN]*4 + [UP | A]*4)
        self.assertEqual([solo_counsel.option("挑击", i, LEFT, 42) for i in range(8)],
                         [DOWN]*4 + [UP | B]*4)

    def test_stop_on_damage_dismount_death_and_a_new_life(self):
        for change in ("hurt", "hit", "dismount", "dead", "stock", "badge"):
            with self.subTest(change=change):
                guard, s, c, m, p = self.summon()
                for i in range(1, 5):
                    self.assertEqual(guard.decide(i, s, c, m)[0], DOWN)
                if change == "hurt":
                    c[36]["hp"] -= 1
                elif change == "hit":
                    m[36]["mode"] = 8
                elif change == "dismount":
                    c[28].update(role=45, form=45)
                elif change == "dead":
                    c[28]["hp"] = 0
                elif change == "stock":
                    p["lives_with_current"] = 1
                else:
                    p["form_hint"] = "夏侯惇"
                self.assertFalse((guard.decide(5, s, c, m) or (0,))[0] & (B | D))


if __name__ == "__main__":
    unittest.main()
