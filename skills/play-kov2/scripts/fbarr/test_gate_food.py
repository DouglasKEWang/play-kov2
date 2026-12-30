"""Zhou Tai food routing. Only the transformed, idle scholar may dismiss."""
import unittest

if __package__:
    from .live_gate_food import GateFood
    from .pgm import A, D, LEFT, UP
else:
    from live_gate_food import GateFood
    from pgm import A, D, LEFT, UP


def field(hp1=6, hp2=38, heal=24):
    s = dict(chapter=5, chapter_signal=7, phase_byte=0, section_signal=1,
             players={}, enemies=[], drops=[
                 dict(kind="food", center_x=123, lane_y=138, observed_heal_pixels=heal)])
    c = {28: dict(role=36, form=36, hp=0)}
    m = {}
    for i, char, role, original, form, hp in ((1, 5, 29, 5, "夏侯惇", hp1), (2, 11, 13, 13, None, hp2)):
        s["players"][i] = dict(hp_pixels=hp, character_id=char, form_hint=form, position_valid=True,
                               pose_hint=None, panel_closed=True, open_panel=None)
        c[35+i] = dict(role=role, form=original, hp=hp)
        m[35+i] = dict(mode=2, world_x=710 + 100*i, world_y=200, vertical_offset=0)
    return s, c, m


class GateFoodTests(unittest.TestCase):
    def test_verified_food_preserves_other_seat_and_limits_key(self):
        s, c, m = field()
        action = GateFood()
        for f in range(705, 709):
            self.assertEqual(action.retire(f, s, c, m, (0, LEFT | UP)), (D, LEFT | UP))
        self.assertIsNone(action.retire(709, s, c, m, (0, LEFT | UP)))

    def test_gate_tracks_the_size_of_the_heal(self):
        for hp1, hp2, heal, expected in ((10, 16, 24, False), (3, 41, 24, True),
                                         (8, 32, 24, True), (8, 31, 24, False),
                                         (8, 31, 12, True), (16, 54, 12, False),
                                         (0, 40, 24, False), (9, 0, 24, False),
                                         (8, 41, None, False)):
            with self.subTest(hp=(hp1, hp2), heal=heal):
                keys = GateFood().retire(400, *field(hp1, hp2, heal), (0, 0))
                self.assertEqual(keys, (D, 0) if expected else None)

    def test_table_and_threat_guards(self):
        for prop in (dict(chapter=6), dict(chapter_signal=5), dict(phase_byte=1),
                     dict(section_signal=2), dict(enemies=[dict(slot=1)]), dict(enemies=None),
                     dict(boss=dict(name="周泰")), dict(second_boss=dict(name="孙权")),
                     dict(transition=True), dict(prompt="choice"), dict(position_suspended=True),
                     dict(pause_combat=True), dict(exit_hint=True)):
            s, c, m = field()
            s.update(prop)
            with self.subTest(prop=prop):
                self.assertIsNone(GateFood().retire(400, s, c, m, (0, 0)))

    def test_no_drop_or_not_food(self):
        for prop in (dict(kind="inventory"), dict(center_x=None), dict(lane_y=None),
                     dict(center_x=-1), dict(lane_y=224), dict(observed_heal_pixels=0)):
            s, c, m = field()
            s["drops"][0].update(prop)
            with self.subTest(prop=prop):
                self.assertIsNone(GateFood().retire(81, s, c, m, (0, 0)))
        s, c, m = field()
        s["drops"].clear()
        self.assertIsNone(GateFood().retire(81, s, c, m, (0, 0)))

    def test_live_hp_identity_and_action_checks(self):
        for k, prop in ((28, dict(role=29)), (28, dict(hp=1)), (36, dict(role=5)),
                        (36, dict(form=11)), (36, dict(hp=9)), (37, dict(hp=40)),
                        (37, dict(role=11)), (38, dict(hp=30))):
            s, c, m = field()
            c.setdefault(k, {}).update(prop)
            with self.subTest(k=k, prop=prop):
                self.assertIsNone(GateFood().retire(1, s, c, m, (0, 0)))
        for i in (1, 2):
            for prop in (dict(panel_closed=False), dict(open_panel="items"), dict(pose_hint="attack"),
                         dict(position_valid=False), dict(form_hint="程昱"), dict(character_id=7)):
                s, c, m = field()
                s["players"][i].update(prop)
                with self.subTest(i=i, prop=prop):
                    self.assertIsNone(GateFood().retire(200, s, c, m, (0, 0)))
            s, c, m = field()
            m[35+i]["mode"] = 8
            self.assertIsNone(GateFood().retire(202, s, c, m, (0, 0)))
        self.assertIsNone(GateFood().retire(603, *field(), (A, 0)))

    def test_abort_as_soon_as_xiahou_leaves(self):
        s, c, m = field()
        action = GateFood()
        self.assertEqual(action.retire(124, s, c, m, (0, A)), (D, A))
        c[36]["role"] = 5
        self.assertIsNone(action.retire(125, s, c, m, (0, A)))


if __name__ == "__main__":
    unittest.main()
