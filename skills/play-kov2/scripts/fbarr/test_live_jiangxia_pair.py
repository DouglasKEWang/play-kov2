"""Jiangxia combat, panel interruption and hut exit in a two-seat game."""
import unittest

if __package__:
    from . import live_jiangxia_pair as j
else:
    import live_jiangxia_pair as j


def actor(x, y, mode=2, z=0):
    return dict(world_x=x, world_y=y, mode=mode, vertical_offset=z)


class QuartetTests(unittest.TestCase):
    def setUp(self):
        self.ai = j.RiverRiders()
        players = {i: dict(character_id=hero, position_valid=True, hp_pixels=24, lives_with_current=1,
                           sprite_index=i-1, gauge_full=2 if i == 2 else 0)
                   for i, hero in ((1, 5), (2, 11))}
        players[2]["weapon_id_hint"] = "0x0243"
        self.s = dict(chapter=4, phase_byte=0, section_signal=10, players=players,
                      sprites=[[0]*5+[1], [0]*5+[1]])
        self.m = {36: actor(360, 165), 37: actor(355, 173)}
        self.c = {36: dict(role=5, form=5, hp=24), 37: dict(role=13, form=13, hp=47)}
        for k, x in enumerate((112, 3, 0, 65533), 28):
            self.c[k] = dict(role=52, hp=93)
            self.m[k] = actor(x, 172)

    def step(self, f):
        return self.ai.poll(f, self.s, self.c, self.m)

    def test_starts_only_on_a_visible_mounted_wave_and_no_menu(self):
        for where, key, value in ((self.s, "chapter", 3), (self.s, "section_signal", 0),
                                  (self.s["players"][2], "open_panel", True),
                                  (self.s["players"][2], "gauge_full", 1),
                                  (self.s["players"][1], "gauge_full", 1),
                                  (self.s["players"][2], "weapon_id_hint", None),
                                  (self.c[31], "role", 53), (self.m[30], "world_x", 65533),
                                  (self.m[37], "vertical_offset", -4)):
            old = where.get(key)
            where[key] = value
            self.assertIsNone(self.step(0))
            where[key] = old
        self.c[38] = dict(hp=34)
        self.assertIsNone(self.step(0))

    def test_unpaid_and_missed_moves_do_not_get_a_second_attempt(self):
        for paid in (False, True):
            self.setUp()
            self.assertEqual(self.step(10)[1:], (j.UP, j.DOWN))
            self.assertFalse(self.ai.paid)
            if paid:
                self.s["players"][2]["gauge_full"] = 1
            for f in range(11, 91):
                result = self.step(f)
                self.assertIsNone(self.ai.second)
            self.assertIsNone(result)

    def test_new_group_requires_confirmed_damage_and_turns_to_face_the_crossing(self):
        for f in range(14):
            self.step(f)
        self.s["section_signal"] = 0
        self.s["players"][2]["gauge_full"] = 1
        self.c[28]["hp"] -= 10
        self.m[28] = actor(181, 174)
        self.assertEqual(self.step(14)[1:], (j.DOWN, 0))
        self.assertIsNone(self.ai.second)
        self.m[29] = actor(196, 173)
        self.assertEqual(self.step(15)[2], j.UP)
        self.assertEqual(self.ai.second, 15)
        self.s["sprites"][1][5] = 0
        self.assertIsNone(self.step(16))

    def test_damage_or_missing_frame_cancels_the_interception(self):
        self.step(12)
        self.assertIsNone(self.step(14))
        self.setUp()
        self.step(1)
        self.c[36]["hp"] -= 1
        self.assertIsNone(self.step(2))


class RiverTests(unittest.TestCase):
    def setUp(self):
        self.ai = j.RiverFight()
        self.s = dict(chapter=3, phase_byte=2, section_signal=5, boss=dict(name="司马懿", slot=1),
                      players={1: dict(character_id=5), 2: dict(character_id=11)})
        self.c = {28: dict(role=23, form=23, hp=704), 31: dict(role=23, form=23, hp=100),
                  36: dict(role=5, form=5, hp=24), 37: dict(role=13, form=13, hp=16)}
        self.m = {28: actor(1690, 180), 31: actor(1850, 180),
                  36: actor(1740, 180), 37: actor(1760, 180)}

    def step(self, f=100):
        return self.ai.poll(f, self.s, self.c, self.m)

    def test_jab_and_launcher_follow_the_body_instead_of_the_clone(self):
        self.assertEqual(self.step(), (j.LEFT | j.A, j.DOWN))
        self.assertEqual(self.step(101), (j.LEFT | j.A, j.DOWN))
        self.step(102)
        self.assertEqual(self.step(103), (0, j.UP | j.A))
        self.c[28]["hp"] = 0
        self.assertIsNone(self.step(104))

    def test_cancel_does_not_carry_keys_to_the_next_room(self):
        self.step()
        self.s.update(phase_byte=3)
        self.assertIsNone(self.step(101))
        self.s.update(phase_byte=2)
        self.assertEqual(self.step(102), (j.LEFT | j.A, j.DOWN))

    def test_guard_requires_the_attack_to_share_our_lane(self):
        self.m[28].update(mode=3)
        self.m[37].update(world_y=206)
        self.assertEqual(self.step(), (j.LEFT | j.C, j.UP))

    def test_interruption_by_damage_rechecks_lane(self):
        self.step()
        self.c[37]["hp"] = 7
        self.m[37].update(mode=8)
        for f in (101, 102, 103):
            keys = self.step(f)
        self.assertEqual(keys[1], 0)
        self.assertFalse(self.ai.queue[2])

    def test_skip_frames_and_unconfirmed_opponents(self):
        self.step()
        self.assertIsNone(self.step(160))
        self.s["boss"]["slot"] = 4
        self.assertIsNone(self.step(161))
        self.s["boss"]["slot"] = 1
        self.c[28]["role"] = 32
        self.assertIsNone(self.step(162))
        self.c[28]["role"] = 23
        self.m[28].pop("world_x")
        self.assertIsNone(self.step(163))

    def test_no_takeover_when_another_action_is_active(self):
        for key in ("transition", "prompt", "second_boss"):
            self.s[key] = True
            self.assertIsNone(self.step(), key)
            self.s.pop(key)
        self.s["players"][1]["open_panel"] = "items"
        self.assertIsNone(self.step())
        self.s["players"][1].clear()
        self.assertIsNone(self.step())

    def test_team_scope_and_revival(self):
        self.c[38] = dict(hp=2)
        self.assertIsNone(self.step())
        del self.c[38]
        self.c[36]["role"] = 29
        self.assertIsNone(self.step())
        self.c[36]["role"] = 5
        self.step()
        self.c[36]["hp"] = 0
        del self.s["players"][1]
        for f in (101, 102, 103):
            keys = self.step(f)
        self.assertEqual(keys, (0, j.UP | j.A))

    def test_off_screen_pursuit_follows_live_distance(self):
        self.m[28]["world_x"] = 1277
        self.assertEqual(self.step(), (j.LEFT, j.LEFT))
        self.assertEqual(self.step(101), (j.LEFT, j.LEFT))
        self.step(102)
        self.assertEqual(self.step(103), (0, 0))

    def test_after_the_hut_walk_left_until_the_next_enemy(self):
        self.s.update(phase_byte=3, section_signal=8, boss=None, camera={"x": 1238})
        self.c.pop(28)
        self.c.pop(31)
        self.assertTrue(j.bridge(self.s, self.c, self.m))
        for key in ("drops", "prompt", "chests", "boss"):
            self.s[key] = True
            self.assertFalse(j.bridge(self.s, self.c, self.m), key)
            self.s.pop(key)
        self.c[28] = dict(role=32, hp=704)
        self.assertFalse(j.bridge(self.s, self.c, self.m))
        del self.c[28]
        self.s["camera"]["x"] = 1024
        self.assertFalse(j.bridge(self.s, self.c, self.m))
