"""China 204. Sha Moke's direct route, not the wooden-ox chamber."""
import unittest

if __package__:
    from .live_cavern_exit import FireCaveExit
    from .live_duo import Controller
    from .pgm import LEFT, RIGHT, UP
    from .test_live_tactics import body, pack, scene
else:
    from live_cavern_exit import FireCaveExit
    from live_duo import Controller
    from pgm import LEFT, RIGHT, UP
    from test_live_tactics import body, pack, scene


def cleared():
    s, c, m = scene(who=5)
    ally, actors, _ = scene(seat=2)
    s["players"].update(ally["players"])
    s.update(chapter=6, chapter_signal=6, phase_byte=1, section_signal=4, timer_hint=8,
             camera=dict(x=1341, y=35), enemies=[], drops=[])
    s["sprites"].append([351, 89, 48, 49, 7, 2, 0x56819A])
    c[37] = actors[37]
    c[28].update(role=43, form=43, hp=0)
    c[29] = dict(role=66, form=66, hp=133)
    m.update({28: body(1693, 247, 11), 29: body(1920, 186),
              36: body(1767, 192), 37: body(1501, 200)})
    return s, c, m


class FireCaveExitTests(unittest.TestCase):
    def test_controller_steers_each_seat_toward_the_same_marker(self):
        s, c, m = cleared()
        control = Controller()
        self.assertEqual(control.decide(1, s, c, m), (UP | LEFT, UP | RIGHT))
        self.assertIn("火焰洞", control.label)
        m[36] = body(1718, 155)
        m[37] = body(1767, 144)
        s["camera"]["x"] += 12
        s["sprites"][-1][0] -= 12
        self.assertEqual(control.decide(2, s, c, m), (UP, UP | LEFT))

    def test_no_marker_or_same_shape_in_the_wrong_place(self):
        for index, value in ((0, 315), (1, 81), (5, 0), (6, 0x56777B)):
            s, c, m = cleared()
            s["sprites"][-1][index] = value
            self.assertIsNone(FireCaveExit().poll(1, s, c, m))

    def test_brief_blink_is_allowed_but_a_seek_or_old_marker_is_not(self):
        s, c, m = cleared()
        pilot = FireCaveExit()
        s["sprites"].append(s["sprites"][-1])
        self.assertIsNotNone(pilot.poll(10, s, c, m))
        del s["sprites"][-2:]
        for f in range(11, 111):
            self.assertEqual(pilot.poll(f, s, c, m)[1:], (UP | LEFT, UP | RIGHT))
        self.assertIsNone(pilot.poll(111, s, c, m))
        self.assertIsNotNone(pilot.poll(200, *cleared()))
        self.assertIsNone(pilot.poll(202, s, c, m))

    def test_each_missing_seat_must_already_have_passed_the_top_edge(self):
        for i in (1, 2):
            s, c, m = cleared()
            del s["players"][i]
            self.assertIsNone(FireCaveExit().poll(1, s, c, m))
            m[35 + i] = body(1735, 136)
            m[38 - i] = body(1744, 144)
            move = FireCaveExit().poll(1, s, c, m)
            self.assertIn(f"{i}P", move[0])
            self.assertEqual((move[i], move[3-i]), (0, UP | LEFT))
            m[35 + i] = body(1744, 136)
            self.assertIsNone(FireCaveExit().poll(2, s, c, m))

    def test_finish_pickups_first_unless_running_out_of_time(self):
        s, c, m = cleared()
        at = FireCaveExit()
        s["drops"] = [dict(kind="inventory", item_id="0x022D")]
        self.assertIsNone(at.poll(1, s, c, m))
        s["timer_hint"] = 4
        self.assertIsNotNone(at.poll(2, s, c, m))
        s["timer_hint"] = 8
        self.assertIsNone(at.poll(3, s, c, m))
        s["drops"] = []
        self.assertIsNotNone(at.poll(4, s, c, m))
        s["drops"] = [dict(kind="unknown")]
        self.assertIsNotNone(at.poll(5, s, c, m))

    def test_never_take_wooden_ox_or_other_chapters_and_teams(self):
        for change in (dict(chapter=5), dict(chapter_signal=7), dict(phase_byte=6),
                       dict(section_signal=6), dict(section_signal=7), dict(section_signal=8),
                       dict(fire_cave=dict(area="entrance")), dict(timer_hint=99),
                       dict(timer_hint=0), dict(prompt="vote"), dict(transition=True),
                       dict(boss=dict(name="沙摩柯")), dict(pause_combat=True), dict(enemies=[{}])):
            s, c, m = cleared()
            s.update(change)
            with self.subTest(change=change):
                self.assertIsNone(FireCaveExit().poll(1, s, c, m))

    def test_route_depends_on_scene_not_wooden_ox_stock(self):
        s, c, m = cleared()
        pack(s["players"][1], ("0x0221", 1))
        self.assertIsNotNone(FireCaveExit().poll(1, s, c, m))
        s["section_signal"] = 8
        self.assertIsNone(FireCaveExit().poll(1, s, c, m))
        pack(s["players"][1])
        self.assertIsNone(FireCaveExit().poll(1, s, c, m))

    def test_living_boss_nearby_bull_different_role_or_busy_seat(self):
        for actor, key, value in ((28, "hp", 1), (28, "form", 42), (29, "role", 49),
                                  (36, "role", 7), (37, "form", 39), (37, "hp", 0), (38, "hp", 1)):
            s, c, m = cleared()
            c.setdefault(actor, {})[key] = value
            self.assertIsNone(FireCaveExit().poll(1, s, c, m))
        for slot, key, value in ((28, "mode", 10), (29, "world_x", 1700), (36, "mode", 6),
                                 (37, "vertical_offset", -20)):
            s, c, m = cleared()
            m[slot][key] = value
            self.assertIsNone(FireCaveExit().poll(1, s, c, m))
        for change in (dict(position_valid=False), dict(character_id=4), dict(open_panel=True),
                       dict(panel_closed=False)):
            s, c, m = cleared()
            s["players"][2].update(change)
            self.assertIsNone(FireCaveExit().poll(1, s, c, m))
