"""Two-survivor Zhou Tai branch. No ROM or emulator required."""
import unittest

if __package__:
    from .live_gate_pair import DRAGON, GatePair, LOTUS, XIAHOU_SEAL
    from .pgm import A, C, D, DOWN, LEFT, UP
else:
    from live_gate_pair import DRAGON, GatePair, LOTUS, XIAHOU_SEAL
    from pgm import A, C, D, DOWN, LEFT, UP


def player(char, gear, code):
    return dict(character_id=char, weapon_id_hint=gear, panel_closed=True, position_valid=True,
                open_panel=None, pose_hint=False, form_hint=None, gauge_full=0,
                inventory_slot_count=1, item_candidates=[dict(slot=1, id=code, count=1)],
                hud_item_count=1, hud_item_id=code, selected_slot=1)


def scene():
    s = dict(chapter=5, chapter_signal=7, phase_byte=0, section_signal=1, camera=dict(x=720),
             players={1: player(5, "0x024C", XIAHOU_SEAL), 2: player(11, "0x0243", DRAGON)},
             boss=dict(name="周泰", slot=1), effects={"artifact_counters": {}}, pause_combat=False)
    c = {k: dict(role=role, form=role, hp=v) for k, role, v in ((28, 36, 810), (36, 5, 52), (37, 13, 43))}
    m = {k: dict(world_x=x, world_y=180, mode=2, vertical_offset=0)
         for k, x in ((28, 1250), (36, 1100), (37, 1130))}
    return s, c, m


def begin(pair, s, c, m, f=320):
    pair.poll(f, s, c, m)
    m[28]["world_x"] -= 5
    return pair.poll(f + 1, s, c, m)


def debit(s):
    s["players"][2].update(inventory_slot_count=0, item_candidates=[], hud_item_id=None)


def charge():
    s, c, m = scene()
    pair = GatePair()
    begin(pair, s, c, m)
    debit(s)
    s["effects"]["artifact_counters"][DRAGON] = 25
    pair.poll(322, s, c, m)
    return pair, s, c, m


class GatePairTests(unittest.TestCase):
    def test_wait_for_visible_movement(self):
        s, c, m = scene()
        pair = GatePair()
        self.assertEqual(pair.poll(320, s, c, m)[1:], (0, 0))
        self.assertEqual(pair.poll(321, s, c, m)[1:], (0, 0))
        m[28]["world_x"] -= 5
        self.assertEqual(pair.poll(322, s, c, m)[2], D)

    def test_static_boss_never_blocks_progress_indefinitely(self):
        s, c, m = scene()
        hero = GatePair()
        for frame in range(180):
            self.assertEqual(hero.poll(frame, s, c, m)[1:], (0, 0))
        self.assertIsNone(hero.poll(180, s, c, m))
        self.assertIsNone(hero.poll(181, s, c, m))
        self.assertFalse(hero.team)
        s["players"][3] = {}
        self.assertIsNone(GatePair().poll(100, s, c, m))

    def test_first_supports_second_realigns_before_wheel(self):
        s, c, m = scene()
        m[36]["world_x"] = 980
        self.assertEqual(begin(GatePair(), s, c, m)[2], LEFT | UP)

    def test_wrong_stage_or_cannot_act(self):
        for row in (dict(chapter=4), dict(phase_byte=1), dict(chapter_signal=5), dict(section_signal=2),
                    dict(prompt="choice"), dict(prompt="dialogue"), dict(position_suspended=True),
                    dict(transition=True), dict(exit_hint=True), dict(pause_combat=True), dict(camera={}),
                    dict(boss={"name": "孙权"}), dict(boss=None), dict(second_boss={"name": "孙权"})):
            s, c, m = scene()
            s.update(row)
            with self.subTest(row=row):
                self.assertIsNone(begin(GatePair(), s, c, m))

    def test_wrong_actors(self):
        for k, key, val in ((28, "role", 35), (28, "form", 35), (28, "hp", 0), (36, "form", 13),
                            (36, "role", 29), (36, "hp", 0), (37, "role", 5), (37, "hp", 0),
                            (38, "hp", 10), (39, "hp", 10)):
            s, c, m = scene()
            c.setdefault(k, {})[key] = val
            with self.subTest(k=k, key=key):
                self.assertIsNone(begin(GatePair(), s, c, m))

    def test_no_inventory_or_gear(self):
        for k, key, val in ((1, "weapon_id_hint", "0x024D"), (2, "weapon_id_hint", "0x0242"),
                            (2, "character_id", 1), (2, "inventory_slot_count", 2),
                            (2, "inventory_slot_count", None), (2, "item_candidates", []),
                            (2, "item_candidates", [dict(id=DRAGON, count=0, slot=1)]),
                            (2, "form_hint", "曹仁"), (2, "open_panel", "equipment"),
                            (2, "position_valid", False)):
            s, c, m = scene()
            s["players"][k][key] = val
            with self.subTest(k=k, key=key):
                self.assertIsNone(begin(GatePair(), s, c, m))
        for k in (1, 2):
            s, c, m = scene()
            del s["players"][k]
            self.assertIsNone(begin(GatePair(), s, c, m))

    def test_recheck_icon(self):
        s, c, m = scene()
        s["players"][2]["hud_item_count"] = 2
        self.assertNotEqual(begin(GatePair(), s, c, m)[2], D)
        s["players"][2].update(hud_item_count=1, hud_item_id=LOTUS)
        self.assertEqual(begin(GatePair(), s, c, m)[2], C)

    def test_must_debit_and_show_effect(self):
        for empty in (False, True):
            s, c, m = scene()
            pair = GatePair()
            self.assertEqual(begin(pair, s, c, m)[2], D)
            if empty:
                debit(s)
            else:
                s["effects"]["artifact_counters"][DRAGON] = 25
            pair.poll(322, s, c, m)
            self.assertFalse(pair.charged)
            debit(s)
            s["effects"]["artifact_counters"][DRAGON] = 25
            pair.poll(323, s, c, m)
            self.assertTrue(pair.charged)
            c[36]["hp"] = 0
            self.assertIsNone(pair.poll(324, s, c, m))

    def test_gap_cancels(self):
        pair, s, c, m = charge()
        self.assertIsNone(pair.poll(324, s, c, m))
        self.assertFalse(pair.team)

    def test_different_clock_and_hp_same_choice(self):
        s, c, m = scene()
        action = begin(GatePair(), s, c, m)
        s, c, m = scene()
        c[36]["hp"], c[37]["hp"], c[28]["hp"] = 57, 24, 713
        self.assertEqual(action, begin(GatePair(), s, c, m, 98765))

    def test_launch_requires_damage_motion_and_meter(self):
        for hurt, knockback, bars in ((False, True, 1), (True, False, 1),
                                      (True, True, 0), (True, True, 1)):
            pair, s, c, m = charge()
            for k in (36, 37):
                m[k]["world_x"] = 1100
            m[28].update(mode=12, world_x=1135, vertical_offset=-20)
            s["players"][2]["gauge_full"] = bars
            s["effects"]["bagua"] = dict(stone_ticks=212)
            self.assertEqual(pair.poll(323, s, c, m)[1:], (0, A))
            c[28]["hp"] -= 6 if hurt else 0
            m[28].update(mode=8 if knockback else 12, vertical_offset=-50)
            for f in range(324, 353):
                action = pair.poll(f, s, c, m)
            with self.subTest(hurt=hurt, knockback=knockback, bars=bars):
                self.assertEqual(action[2], DOWN if hurt and knockback and bars else 0)

    def test_launch_rechecks_target_and_pause_before_first_input(self):
        for change in ("recovered", "no_damage", "paused"):
            pair, s, c, m = charge()
            for k in (36, 37):
                m[k]["world_x"] = 1100
            m[28].update(mode=12, world_x=1135, vertical_offset=-20)
            s["players"][2]["gauge_full"] = 1
            s["effects"]["bagua"] = dict(stone_ticks=212)
            self.assertEqual(pair.poll(323, s, c, m)[1:], (0, A))
            c[28]["hp"] -= 6
            m[28].update(mode=8, vertical_offset=-50)
            for f in range(324, 352):
                self.assertEqual(pair.poll(f, s, c, m)[2], A if f < 327 else 0)
            if change == "recovered":
                m[28]["mode"] = 3
            elif change == "no_damage":
                c[28]["hp"] += 6
            else:
                s["pause_combat"] = True
            with self.subTest(change=change):
                self.assertEqual(pair.poll(352, s, c, m)[2], 0)
                if change == "paused":
                    s["pause_combat"] = False
                    self.assertEqual(pair.poll(353, s, c, m)[2], DOWN)

    def test_expiry_uses_current_landing_side(self):
        for edge in (False, True):
            pair, s, c, m = charge()
            m[28].update(mode=8, world_x=s["camera"]["x"] + (484 if edge else 102))
            s["effects"]["artifact_counters"].clear()
            pair.poll(323, s, c, m)
            self.assertTrue(pair.expired)
            self.assertEqual(pair.right_edge, edge)

    def test_return_from_wall_and_cross_up(self):
        pair, s, c, m = charge()
        c[36]["role"] = 29
        pair.team[0].attempts[XIAHOU_SEAL] = 1
        m[28].update(mode=8, world_x=1160)
        s["effects"]["artifact_counters"].clear()
        pair.team[0].ready = 324
        pair.poll(323, s, c, m)
        m[28]["world_x"] = 1220
        self.assertEqual(pair.poll(324, s, c, m)[1:], (LEFT, 0))
        m[28].update(mode=3, world_x=m[36]["world_x"])
        self.assertEqual(pair.poll(325, s, c, m)[1], DOWN)


if __name__ == "__main__":
    unittest.main()
