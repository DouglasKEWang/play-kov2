"""Tests of the optional first-player Changban Bridge route in mainland 204."""

import struct
import unittest

if __package__:
    from . import kov2_state, solo_changban, solo_equip, solo_spear as spear
    from .pgm import A, B, C, D, DOWN, LEFT, UP
else:
    import kov2_state
    import solo_changban
    import solo_equip
    import solo_spear as spear
    from pgm import A, B, C, D, DOWN, LEFT, UP


def bridge(hero=10):
    role = spear.reactions.PLAYER_ROLES[hero]
    p = dict(character_id=hero, inventory_slot_count=0, item_candidates=[], hp_pixels=78,
             lives_with_current=2, panel_closed=True, gauge_full=1, position_valid=True,
             center_x=33, lane_y=122)
    s = dict(players={1: p}, chapter=3, chapter_signal=3, phase_byte=1, section_signal=4, pause_combat=False,
             boss={"name": "张郃"}, second_boss={"name": "孟获"}, camera=dict(x=1024, y=6))
    c = {28: dict(role=32, hp=270), 30: dict(role=41, hp=154), 36: dict(role=role, form=role, hp=98)}
    m = {36: dict(world_x=1057, world_y=128, mode=2, vertical_offset=0)}
    return s, c, m, p


class TestStarterRelease(unittest.TestCase):
    def quiet(self, hero=1, new="0x0241"):
        s, c, m, p = bridge(hero)
        s.update(chapter=2, chapter_signal=2, phase_byte=4, section_signal=1,
                 boss=None, second_boss=None, timer_hint=10)
        p["center_x"] = 418
        c[28]["hp"] = c[30]["hp"] = 0
        old = f"0x02{solo_equip.live_pack.weapons.CHALLENGE[hero % 9][0]:02X}"
        p.update(weapon_id_hint=new, inventory_slot_count=1, selected_slot=1,
                 item_candidates=[dict(slot=1, id=old, count=1)], hud_item_id=old, hud_item_count=1)
        return s, c, m, p

    def test_old_weapon_can_be_dropped_after_a_failed_exchange_or_accidental_pickup(self):
        for hero, new in ((1, "0x0241"), (2, "0x0243"), (6, "0x024F"), (13, "0x0249"),
                          (12, "0x025D"), (16, "0x0253"), (4, "0x024B"), (11, "0x0243"),
                          (14, "0x0262")):
            s, c, m, p = self.quiet(hero, new)
            ai = solo_equip.StarterRelease()
            for f in range(7):
                self.assertIsNone(ai.decide(f, s, c, m))
            for f in range(7, 11):
                self.assertEqual(ai.decide(f, s, c, m)[0], 0)
            self.assertEqual(ai.decide(11, s, c, m)[0], B | C)
            m[36]["mode"] = 6
            for f in range(12, 16):
                self.assertEqual(ai.decide(f, s, c, m)[0], 0)
            self.assertIsNone(ai.confirmed)
            p.update(inventory_slot_count=0, item_candidates=[], hud_item_id=None)
            self.assertEqual(ai.decide(16, s, c, m)[0], 0)
            self.assertEqual(ai.confirmed, 16)

    def test_keep_when_specials_locked_out_or_ownership_or_wheel_uncertain(self):
        for hero, new in ((4, "0x024A"), (13, "0x024A"), (12, "0x0246"), (6, "0x0250"),
                          (14, "0x0261"), (8, "0x0255"), (17, "0x0255"), (2, "0x0241")):
            s, c, m, p = self.quiet(hero, new)
            ai = solo_equip.StarterRelease()
            for f in range(18):
                self.assertIsNone(ai.decide(f, s, c, m))

    def test_never_discard_blindly_or_preempt_another_action(self):
        for field, value in (("drops", [1]), ("enemies", [1]), ("boss", {"name": "张郃"}),
                             ("edge_attacks", [1]), ("timer_hint", 4),
                             ("pause_combat", True), ("chests", [1])):
            s, c, m, p = self.quiet()
            ai = solo_equip.StarterRelease()
            self.assertIsNone(ai.decide(1, s, c, m))
            s[field] = value
            self.assertIsNone(ai.decide(2, s, c, m))
            for f in range(3, 16):
                self.assertIsNone(ai.decide(f, s, c, m))
        for field, value in (("hud_item_id", "0x021B"), ("selected_slot", 2),
                             ("inventory_slot_count", 2), ("form_hint", "曹仁")):
            s, c, m, p = self.quiet()
            ai = solo_equip.StarterRelease()
            p[field] = value
            for f in range(18):
                self.assertIsNone(ai.decide(f, s, c, m))
        s, c, m, p = self.quiet()
        ai = solo_equip.StarterRelease()
        for f in range(10):
            self.assertIsNone(ai.decide(f, s, c, m, blocked=f % 2 == 0))
        s["players"][2] = p.copy()
        for f in range(10, 13):
            self.assertIsNone(ai.decide(f, s, c, m))

    def test_dock_only_while_waiting_and_release_before_bc(self):
        s, c, m, p = self.quiet()
        s.update(chapter=4, chapter_signal=4, phase_byte=1, section_signal=1, timer_hint=9)
        m[36].update(world_x=403, world_y=236)
        ai = solo_equip.StarterRelease()
        for i in range(16):
            self.assertIsNone(ai.decide(i, s, c, m))
        for i in range(16, 27):
            self.assertIsNone(ai.decide(i, s, c, m, dock=True))
        for i in range(27, 31):
            self.assertEqual(ai.decide(i, s, c, m, dock=True)[0], 0)
        self.assertEqual(ai.decide(31, s, c, m, dock=True)[0], B | C)
        p["hud_item_id"] = "0x021B"
        self.assertIsNone(ai.decide(32, s, c, m, dock=True))
        self.assertIsNone(ai.confirmed)

    def test_mang_zhang_fei_on_the_sloping_rail(self):
        for role, x, y, selected, discard in (
                (10, 425, 230, True, True), (10, 424, 231, True, True),
                (10, 407, 232, True, True), (10, 406, 233, True, True),
                (10, 398, 231, True, False), (10, 424, 229, True, False),
                (1, 424, 231, True, False), (10, 424, 231, False, False)):
            with self.subTest(role=role, x=x, y=y, selected=selected):
                ai = solo_equip.StarterRelease()
                s, c, m, p = self.quiet(role)
                s.update(chapter=4, chapter_signal=4, phase_byte=1, section_signal=1, timer_hint=9)
                m[36].update(world_x=x, world_y=y)
                p.update(inventory_slot_count=2)
                p["item_candidates"].append(dict(slot=2, id="0x021B", count=1))
                if not selected:
                    p.update(hud_item_id="0x021B", selected_slot=2)
                keys = [(ai.decide(f, s, c, m, dock=True) or (0,))[0] for f in range(16)]
                self.assertEqual(keys, [0] * 15 + [B | C if discard else 0])
                self.assertIsNone(ai.confirmed)

    def test_dock_must_keep_the_highlight_after_closing_the_wheel(self):
        s, c, m, p = self.quiet(2, "0x0243")
        s.update(chapter=4, chapter_signal=4, phase_byte=1, section_signal=1, timer_hint=9)
        m[36].update(world_x=404, world_y=235)
        p.update(hud_item_id="0x022A", selected_slot=2, inventory_slot_count=2)
        p["item_candidates"].append(dict(slot=2, id="0x022A", count=1))
        ai = solo_equip.StarterRelease()
        for i in range(11):
            self.assertIsNone(ai.decide(i, s, c, m, dock=True))
        self.assertEqual(ai.decide(11, s, c, m, dock=True)[0], C)
        p.update(hud_item_id="0x0242", selected_slot=1)
        for i in range(12, 18):
            self.assertEqual(ai.decide(i, s, c, m, dock=True)[0], 0)
        self.assertEqual(ai.decide(18, s, c, m, dock=True)[0], B | C)
        p["item_candidates"][0]["count"] = 2
        self.assertIsNone(ai.decide(19, s, c, m, dock=True))


class ShipIntro(unittest.TestCase):
    def room(self, hero=10, x=0, highlight=False):
        s, c, m, p = bridge(hero)
        s.update(chapter=4, chapter_signal=4, phase_byte=0, section_signal=0,
                 boss=None, second_boss=None, enemies=[], camera=dict(x=x, y=0))
        c[28]["hp"] = c[30]["hp"] = 0
        p.update(item_candidates=[dict(slot=1, id="0x021B", count=1),
                                  dict(slot=2, id="0x0241", count=1)],
                 inventory_slot_count=2, selected_slot=2 if highlight else 1, hud_item_count=1,
                 hud_item_id="0x0241" if highlight else "0x021B", weapon_id_hint="0x0240")
        m[36].update(world_x=400, world_y=150)
        ai, start = solo_changban.Changban(), 0

        def advance(count):
            nonlocal start
            commands = [ai.spare(f, s, c, m, mode="R") for f in range(start, start + count)]
            start += count
            return [cmd[0] for cmd in commands if cmd and cmd[0]]

        return s, p, ai, advance

    def test_ignored_opening_keeps_the_last_attempt(self):
        s, _, owner, run = self.room()
        self.assertEqual(run(142), [C])
        self.assertEqual(owner.spear.exchange.attempts, 1)
        self.assertIsNone(owner.spear.exchange.used)
        s["enemies"] = [dict(slot=1)]
        self.assertEqual(run(2), [])
        s["enemies"] = []
        self.assertEqual(run(6), [])
        self.assertEqual(run(20), [C])
        self.assertEqual(owner.spear.exchange.attempts, 2)

    def test_scroll_without_visible_opponent(self):
        s, _, owner, run = self.room()
        self.assertEqual(run(80), [C])
        s["camera"]["x"] = 1
        self.assertEqual(run(26), [C])
        self.assertIsNone(owner.spear.exchange.used)

    def test_already_highlighted(self):
        _, _, owner, run = self.room(highlight=True)
        self.assertEqual(run(19), [D])
        self.assertEqual(owner.spear.exchange.attempts, 1)

    def test_wheel_confirmed_during_intro(self):
        _, p, owner, run = self.room()
        self.assertEqual(run(12), [C])
        p.update(open_panel="items", panel_closed=False,
                 panel_slots=[dict(id="0x0241", count=1, selected=True)])
        self.assertEqual(run(9), [C])
        p.update(open_panel=None, panel_closed=True, hud_item_id="0x0241", selected_slot=2)
        self.assertEqual(run(10), [D])
        self.assertFalse(owner.spear.wait_ship)

    def test_other_fighter_or_later_scroll(self):
        for hero, x in ((1, 0), (10, 1), (10, 129)):
            with self.subTest(hero=hero, x=x):
                _, _, owner, run = self.room(hero, x)
                self.assertEqual(run(80), [C, C])
                self.assertEqual(owner.spear.exchange.attempts, 2)


class TestSpear(unittest.TestCase):
    def test_hud_and_combat_ids_must_match_and_ordinary_n_keeps_the_token(self):
        for mode, allowed in (("N", {10}), ("R", {1, 10}), ("C", set()), ("E", set())):
            for hero in range(18):
                s, c, m, p = bridge(hero)
                self.assertEqual(spear.reserve(s, c, p, mode), hero in allowed)
                if hero in allowed:
                    self.assertEqual(solo_changban._choice(p, 75, mode)[0], A)
                else:
                    self.assertIsNone(spear.Spear().decide(7, s, c, m, mode))
        s, c, m, p = bridge(1)
        self.assertEqual(solo_changban._choice(p, 75)[0], B)
        self.assertIsNone(solo_changban.Changban().decide(7, s, c, m))

    def test_reserve_ends_after_retreat_and_does_not_hoard_surplus(self):
        s, c, m, p = bridge()
        self.assertTrue(spear.reserve(s, c, p, "N"))
        for bars in (None, 0, 2, 5):
            p["gauge_full"] = bars
            self.assertFalse(spear.reserve(s, c, p, "N"))
        p["gauge_full"] = 1
        meng = c.pop(30)
        self.assertTrue(spear.reserve(s, c, p, "N"))
        c[30] = meng
        c[30]["hp"] = 1
        self.assertFalse(spear.reserve(s, c, p, "N"))
        s["section_signal"] = 2
        self.assertTrue(spear.reserve(s, c, p, "N"))
        p["form_hint"] = "夏侯惇"
        self.assertFalse(spear.reserve(s, c, p, "N"))

    def test_no_other_targets_no_early_cast_no_full_bag(self):
        for reason in ("threshold", "no_partner", "slot", "other_party", "room", "full", "dead"):
            s, c, m, p = bridge()
            if reason == "threshold":
                c[30]["hp"] = 176
            elif reason == "no_partner":
                c[28]["hp"] = 1
            elif reason == "slot":
                c[36]["role"] = 14
            elif reason == "other_party":
                s["players"][2] = p.copy()
            elif reason == "room":
                s["phase_byte"] = 0
            elif reason == "full":
                p.update(inventory_slot_count=8, item_candidates=[
                    dict(slot=n, id=f"0x022{n}", count=1) for n in range(1, 9)])
            else:
                c[36]["hp"] = 0
            self.assertIsNone(spear.Spear().decide(8, s, c, m, "N"), reason)

    def test_cross_to_bridge_and_confirm_both_coordinates_before_the_move(self):
        s, c, m, p = bridge()
        ai = solo_changban.Changban()
        m[36].update(world_x=1138, world_y=131)
        self.assertEqual(ai.decide(90, s, c, m)[0], LEFT | UP)
        m[36].update(world_x=1057, world_y=128)
        keys = [ai.decide(f, s, c, m)[0] for f in range(91, 105)]
        self.assertEqual(keys, [0] * 6 + [DOWN] * 4 + [UP | B] * 4)
        s["prompt"] = "dialogue"
        self.assertIsNone(ai.decide(105, s, c, m))
        s["prompt"] = None
        p["gauge_full"] = 0
        c[30]["hp"] = 1
        self.assertEqual(ai.decide(106, s, c, m)[0], 0)
        self.assertIsNone(ai.decide(550, s, c, m))

    def test_late_pair_survives_the_section_counter_change(self):
        s, c, m, p = bridge()
        s["section_signal"] = 5
        c[28]["hp"], c[30]["hp"] = 289, 182
        self.assertTrue(spear.reserve(s, c, p, "N"))
        ai = spear.Spear()
        self.assertIsNone(ai.decide(1, s, c, m, "N"))
        c[30]["hp"] = 151
        m[36].update(world_x=1448, world_y=186)
        self.assertEqual(ai.decide(2, s, c, m, "N")[0], LEFT | UP)
        c[30]["hp"] = 1
        self.assertFalse(spear.reserve(s, c, p, "N"))

    def test_guard_interrupts_without_buffering_the_second_half(self):
        s, c, m, p = bridge()
        ai = spear.Spear()
        for f in range(8):
            key = ai.decide(f, s, c, m, "N")[0]
        self.assertEqual(key, DOWN)
        self.assertIsNone(ai.decide(8, s, c, m, "N", guarded=True))
        self.assertEqual(ai.decide(9, s, c, m, "N")[0], 0)
        self.assertEqual(ai.decide(10, s, c, m, "N")[0], 0)

    def test_no_meter_spent_is_not_a_confirmed_shout(self):
        s, c, m, p = bridge()
        ai = spear.Spear()
        for f in range(22):
            ai.decide(f, s, c, m, "N")
        self.assertIsNone(ai.decide(22, s, c, m, "N"))
        self.assertIsNone(ai.cast)
        m[36]["world_x"] = 1138
        self.assertEqual(ai.decide(23, s, c, m, "N")[0], LEFT)

    def test_confirmation_requires_bag_then_a_safe_exchange(self):
        s, c, m, p = bridge()
        ai = spear.Spear()
        s["drops"] = [dict(kind="weapon", item_id="0x0241", center_x=33, lane_y=122)]
        self.assertEqual(ai.decide(1, s, c, m, "N")[0], A)
        self.assertFalse(ai.done)
        s["drops"] = []
        p.update(item_candidates=[dict(slot=1, id="0x0241", count=1)], inventory_slot_count=1,
                 selected_slot=1, hud_item_id="0x0241", hud_item_count=1, weapon_id_hint="0x0240")
        self.assertIsNone(ai.decide(2, s, c, m, "N"))
        self.assertTrue(ai.done)
        self.assertIsNone(ai.exchange.used)
        s.update(boss=None, second_boss=None)
        c[28]["hp"] = c[30]["hp"] = 0
        keys = []
        for f in range(3, 45):
            if f == 14:
                p["weapon_id_hint"], p["hud_item_id"] = "0x0241", "0x0240"
                p["item_candidates"][0]["id"] = "0x0240"
            choice = ai.decide(f, s, c, m, "N")
            if choice and choice[0]:
                keys.append(choice[0])
        self.assertEqual(keys, [D, B | C])

    def test_spear_tag_must_match_its_hud_owner_and_spare(self):
        for hero, standard, upgrade in ((1, 0x3867C0, 0x386800), (10, 0x38B000, 0x38B080)):
            def read(tag, *codes, owner=0x200, seat=0, char=hero, size=None):
                raw = bytearray(0x20000)
                struct.pack_into(">IIHH", raw, 0xDB86 + seat*32, tag, 0xA00000 + 64*seat, 2, owner)
                raw[0x11534 + 0x12E*seat] = len(codes) if size is None else size
                rows = [dict(id=code, count=1) for code in codes]
                return kov2_state._weapon_id_hint(raw, seat, char, rows, {}, [])
            self.assertIsNone(read(standard))
            self.assertEqual(read(standard, "0x0241"), "0x0240")
            self.assertEqual(read(upgrade, "0x0240"), "0x0241")
            self.assertEqual(read(upgrade), "0x0241")
            self.assertIsNone(read(standard, "0x0241", seat=1, owner=0x201))
            self.assertIsNone(read(standard, "0x0241", char=11-hero))
            self.assertIsNone(read(standard, "0x0241", owner=0x201))
            self.assertIsNone(read(upgrade, "0x0240", size=0))
            self.assertIsNone(read(upgrade, "0x0240", "0x025C"))
            self.assertIsNone(read(upgrade, "0x0241"))

    def test_retry_after_crossing_only_when_eligible_safe_and_item_is_real(self):
        for mode, hero, valid in (("N", 1, False), ("R", 1, True), ("N", 10, True),
                                  ("R", 10, True), ("N", 12, False)):
            s, c, m, p = bridge(hero)
            s.update(chapter=4, chapter_signal=4, phase_byte=0, section_signal=0)
            p.update(item_candidates=[dict(slot=1, id="0x0241", count=1)], inventory_slot_count=1,
                     selected_slot=1, hud_item_id="0x0241", hud_item_count=1, weapon_id_hint="0x0240")
            ai = solo_changban.Changban()
            self.assertIsNone(ai.spare(0, s, c, m, mode=mode))
            s.update(boss=None, second_boss=None)
            c[28]["hp"] = c[30]["hp"] = 0
            self.assertIsNone(ai.spare(1, s, c, m, mode=mode, guarded=True))
            keys = [ai.spare(f, s, c, m, mode=mode) for f in range(2, 20)]
            self.assertEqual([x[0] for x in keys if x and x[0]], [D] if valid else [])

    def test_locked_ship_intro_and_flickering_enemy_do_not_exhaust_menu_attempts(self):
        s, c, m, p = bridge()
        s.update(chapter=4, chapter_signal=4, phase_byte=0, section_signal=6, boss=None, second_boss=None)
        c[28]["hp"] = c[30]["hp"] = 0
        p.update(item_candidates=[dict(slot=1, id="0x0241", count=1)], inventory_slot_count=1,
                 selected_slot=1, hud_item_id="0x0241", hud_item_count=1, weapon_id_hint="0x0240")
        ai = solo_changban.Changban()
        for f in range(152):
            self.assertIsNone(ai.spare(f, s, c, m))
        s["section_signal"] = 0
        for f in range(152, 182):
            s["enemies"] = [] if f % 4 < 2 else [dict(slot=1)]
            self.assertIsNone(ai.spare(f, s, c, m))
        self.assertEqual(ai.spear.exchange.attempts, 0)
        s["enemies"] = []
        keys = [ai.spare(f, s, c, m) for f in range(182, 204)]
        self.assertEqual([x[0] for x in keys if x and x[0]], [D])


if __name__ == "__main__":
    unittest.main()
