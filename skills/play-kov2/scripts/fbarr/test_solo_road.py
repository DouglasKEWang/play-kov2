"""Synthetic overlap of the cavalry and the short-cart wave. No saved inputs."""
from types import SimpleNamespace
import unittest

if __package__:
    from . import reactions, solo_road
    from .pgm import A, B, C, DOWN, LEFT, RIGHT, UP
else:
    import reactions
    import solo_road
    from pgm import A, B, C, DOWN, LEFT, RIGHT, UP


def crossing(role=5):
    p = dict(character_id=5 if role == 5 else 11, hp_pixels=24, gauge_full=2,
             center_x=340, lane_y=148, sprite_index=0, position_valid=True,
             weapon_id_hint=None if role == 5 else "0x0243", lives_with_current=1)
    s = dict(chapter=3, phase_byte=1, section_signal=1, camera=dict(x=64, y=16),
             players={1: p}, sprites=[[0]*7], enemies=[],
             road_carts=[dict(xywh=[374, 80, 192, 73], world_y=160, position_valid=True),
                         dict(xywh=[305, 112, 192, 73], world_y=190, position_valid=True)])
    c = {36: dict(role=role, form=role, hp=24), 28: dict(role=52, hp=93)}
    m = {36: dict(mode=2, world_x=404, world_y=164, vertical_offset=0),
         28: dict(mode=1, world_x=618, world_y=147, vertical_offset=0)}
    return s, c, m


def crowd(s, c, m):
    s.update(enemies=[dict(slot=1), dict(slot=2)], road_carts=[])
    for k, dx in ((28, 56), (29, 119)):
        c[k] = dict(role=53, hp=80)
        m[k] = dict(mode=2, world_x=404+dx, world_y=147, vertical_offset=0)


def act(road, frame, scene, key=0, *, guarded=False, busy=False):
    return road.poll(frame, *scene, key, busy=busy, guarded=guarded)


class LastLife(unittest.TestCase):
    def test_only_unassisted_normal_solo_last_life(self):
        counsel = SimpleNamespace(mode="N", enable=True, training=False, uses=0)
        for role in (5, 13):
            s, c, m = crossing(role)
            self.assertTrue(solo_road.eligible(s, c, counsel))
            for k, v in (("mode", "R"), ("enable", False), ("training", True), ("uses", 1)):
                modified = SimpleNamespace(**{**vars(counsel), k: v})
                self.assertFalse(solo_road.eligible(s, c, modified))
            for k, v in (("chapter", 4), ("section_signal", 4), ("phase_byte", 6),
                         ("boss", {"name": "张郃"}), ("well", True), ("prompt", "choice"),
                         ("pause_combat", True), ("position_suspended", True)):
                self.assertFalse(solo_road.eligible(dict(s, **{k: v}), c, counsel))
            self.assertFalse(solo_road.eligible(s, {**c, 37: dict(hp=1)}, counsel))
            s["players"][1].update(lives_with_current=2)
            self.assertFalse(solo_road.eligible(s, c, counsel))
        self.assertFalse(solo_road.eligible(*crossing(6)[:2], counsel))

    def test_rider_and_two_closing_lanes_required(self):
        for case in ("dead", "chasing", "noise", "cart", "far", "on_air", "hurt",
                     "off_lane", "fragile", "busy", "unconfirmed", "wrong_input"):
            with self.subTest(case=case):
                s, c, m = scene = crossing()
                if case == "dead":
                    c[28]["hp"] = 0
                elif case == "chasing":
                    m[28]["world_x"] = 330
                elif case == "noise":
                    c[28]["role"] = 53
                elif case == "cart":
                    s["road_carts"].pop()
                elif case == "far":
                    s["road_carts"][0]["world_y"] = 220
                elif case == "on_air":
                    m[36]["vertical_offset"] = -10
                elif case == "hurt":
                    m[36]["mode"] = 8
                elif case == "off_lane":
                    m[28]["world_y"] = m[36]["world_y"] + 28
                elif case == "fragile":
                    c[36]["hp"] = 8
                key = LEFT | C if case == "wrong_input" else RIGHT | C
                self.assertIsNone(act(solo_road.Road(), 1, scene, key,
                                      guarded=case != "unconfirmed", busy=case == "busy"))

    def test_scholar_presses_once_and_waits_for_two_grounded_targets(self):
        s, c, m = scene = crossing()
        road = solo_road.Road()
        self.assertEqual(act(road, 2, scene, RIGHT | C, guarded=True)[0], A | B)
        self.assertIsNone(act(road, 3, scene, RIGHT | C, guarded=True))
        c[36]["hp"] -= 8
        crowd(*scene)
        m[29]["mode"] = 1
        self.assertIsNone(act(road, 10, scene))
        m[29]["mode"] = 2
        s["players"][1]["gauge_full"] = 1
        self.assertIsNone(act(road, 11, scene))
        s["players"][1]["gauge_full"] = 2
        self.assertEqual([act(road, f, scene)[0] for f in range(12, 17)], [LEFT]*4+[RIGHT | B])
        m[36]["mode"] = 6
        self.assertIsNone(act(road, 17, scene))
        m[36]["mode"] = 2
        self.assertIsNone(act(road, 100, scene))

    def test_spear_guards_instead_of_leaping_then_waits_before_spending(self):
        s, c, m = scene = crossing(13)
        road = solo_road.Road()
        self.assertEqual(act(road, 2, scene, B, guarded=True)[0], RIGHT | C)
        self.assertEqual(act(road, 3, scene)[0], RIGHT | C)
        m[28]["world_x"] = 390
        self.assertIsNone(act(road, 4, scene))
        crowd(*scene)
        s["sprites"][0][5] = 1
        self.assertIsNone(act(road, 10, scene, guarded=True))
        self.assertEqual([act(road, f, scene)[0] for f in range(11, 18)],
                         [DOWN]*3+[LEFT | DOWN]*3+[LEFT | B])
        s["players"][1]["gauge_full"] = 1
        self.assertIsNone(act(road, 18, scene))

    def test_drop_the_motion_on_interruption_or_target_loss(self):
        for case in ("gap", "damage", "target", "wheel", "busy", "duplicate", "takeoff"):
            with self.subTest(case=case):
                s, c, m = scene = crossing(13)
                road = solo_road.Road()
                act(road, 1, scene, B, guarded=True)
                act(road, 2, scene, busy=True)
                crowd(*scene)
                self.assertEqual(act(road, 10, scene)[0], DOWN)
                if case == "damage":
                    c[36]["hp"] -= 1
                if case == "target":
                    c[29]["hp"] = 0
                if case == "wheel":
                    s["players"][1]["open_panel"] = "items"
                if case == "duplicate":
                    s["enemies"][1]["slot"] = 1
                if case == "takeoff":
                    m[28]["vertical_offset"] = -33
                self.assertIsNone(act(road, 12 if case == "gap" else 11, scene, busy=case == "busy"))
                self.assertIsNone(act(road, 13, scene))

    def test_two_blocked_steps_of_a_continuous_retreat(self):
        s, c, m = scene = crossing(13)
        s.update(section_signal=2)
        road = solo_road.Road()

        def step(f, begin=30):
            return road.poll(f, *scene, DOWN, busy=False, guarded=False, retreat=(begin, 198))

        self.assertIsNone(step(30))
        self.assertIsNone(step(31))
        self.assertEqual(step(32)[0], LEFT | UP)
        m[36]["world_y"] -= 1
        self.assertEqual(step(33)[0], LEFT | UP)
        self.assertIsNone(step(34, 34))
        self.assertIsNone(step(40, 34))
        self.assertIsNone(step(41, 34))
        m[36]["world_x"] = 288
        self.assertIsNone(step(42, 34))

    def test_quick_hit_is_abandoned_only_for_a_live_flank(self):
        s, c, m = scene = crossing()
        s.update(section_signal=2)
        road = solo_road.Road()
        c[36]["hp"] = 11
        m[28].update(mode=3, world_x=564)
        self.assertIsNone(act(road, 1, scene, A))
        c[29] = dict(role=52, hp=40)
        m[29] = dict(m[28], world_x=455, mode=2)
        self.assertIsNone(act(road, 2, scene, A))
        m[29]["world_x"] = 350
        # A second, nearer horse on the same side as the charge must
        # not erase the flank on the other side just by occupying a later slot.
        c[30] = dict(c[29])
        m[30] = dict(m[29], world_x=455)
        self.assertIsNone(act(road, 3, scene, A, guarded=True))
        self.assertEqual(act(road, 4, scene, A)[0], LEFT)
        self.assertEqual(act(road, 5, scene)[0], LEFT)
        c[28]["hp"] = 0
        self.assertIsNone(act(road, 6, scene))

    def test_tail_requires_actual_block_and_steady_lane(self):
        hero = dict(center_x=409, lane_y=148, mode=2, vertical_offset=0)
        style = reactions.BloodZhaoYunGuard()
        for enabled, hit, yielded in ((False, False, False), (True, True, False), (True, False, True)):
            guard = reactions.Defense()
            for f in range(21):
                t = reactions.Threat("冲车", 446-6*f, 153, True, 17, 112, cart_width=288)
                hero["mode"] = 8 if 2 < f < 20 else 2
                action = guard._intercept(f, 1, hero, 11 if not hit or f < 6 else 5, style, (t,), enabled)
            self.assertEqual(action == RIGHT | C, yielded)


if __name__ == "__main__":
    unittest.main()
