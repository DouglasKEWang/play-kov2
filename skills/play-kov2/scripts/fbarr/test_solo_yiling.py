"""北彝陵单人木栅栏和投石车。用相对镜头与实时脚线，不读取操作录像。"""
import unittest

if __package__:
    from . import solo_yiling as route
    from .pgm import A, RIGHT, UP, DOWN
else:
    import solo_yiling as route
    from pgm import A, RIGHT, UP, DOWN


def ridge(x=518, y=137, *, hero=6, obstacle=True):
    role = route.reactions.PLAYER_ROLES[hero]
    p = dict(character_id=hero, position_valid=True, sprite_index=0, lives_with_current=1)
    s = dict(chapter_signal=5, phase_byte=1, section_signal=4, players={1: p},
             camera=dict(x=128, y=25), sprites=[(350, 20, 64, 80, 0, 0, 1)])
    if obstacle:
        s["sprites"].append((342, 16, 128, 86, 8, 0, 0x78BF9C))
    c = {36: dict(role=role, form=role, hp=112)}
    m = {36: dict(world_x=x, world_y=y, vertical_offset=0, mode=2)}
    return s, c, m


class YilingTest(unittest.TestCase):
    def tiger(self):
        s, c, m = ridge(hero=12, obstacle=False)
        s.update(section_signal=0, phase_byte=0, pause_combat=False,
                 boss=dict(name="徐晃", hp_pixels=1056, slot=None))
        c[28] = dict(role=39, form=39, hp=1056)
        m[28] = dict(mode=1, vertical_offset=-94)
        p = s["players"][1]
        p.update(panel_closed=True, hp_pixels=112, weapon_id_hint="0x0246",
                 selected_slot=2, hud_item_id="0x0213", hud_item_count=1, inventory_slot_count=2,
                 item_candidates=[dict(slot=1, id="0x0239", count=1), dict(slot=2, id="0x0213", count=1)])
        return s, c, m, p

    def test_artifact_fires_only_once_and_reads_actual_quantity(self):
        s, c, m, p = self.tiger()
        action = route.WhiteTiger()
        self.assertEqual(action.decide(0, s, c, m)[0], route.D)
        self.assertEqual(action.decide(1, s, c, m)[0], 0)
        p["item_candidates"].pop()
        self.assertIn("已扣件", action.decide(2, s, c, m)[1])
        self.assertIsNone(action.decide(3, s, c, m))
        s, c, m, p = self.tiger()
        action = route.WhiteTiger()
        result = [action.decide(f, s, c, m) for f in range(35)]
        self.assertEqual(sum(row is not None and row[0] == route.D for row in result), 1)
        self.assertFalse(any(row and "已扣件" in row[1] for row in result))

    def test_artifact_requires_the_archer_and_the_airborne_entrance(self):
        for pick, key, value in (
                ("player", "character_id", 3), ("player", "weapon_id_hint", "0x0244"),
                ("player", "form_hint", "骑象孟优"), ("player", "position_valid", False),
                ("hero", "role", 42), ("hero", "hp", 0), ("hero", "form", 3),
                ("target", "mode", 2), ("target", "vertical_offset", -27),
                ("scene", "section_signal", 2), ("scene", "prompt", "choice"),
                ("scene", "transition", True), ("scene", "pause_combat", True),
                ("bar", "hp_pixels", 1055), ("bar", "slot", 2), ("bar", "name", "夏侯渊")):
            s, c, m, p = self.tiger()
            {"player": p, "hero": c[36], "target": m[28], "scene": s, "bar": s["boss"]}[pick][key] = value
            self.assertIsNone(route.WhiteTiger().decide(0, s, c, m), (pick, key))
        s, c, m, p = self.tiger()
        c[29] = dict(c[28])
        self.assertIsNone(route.WhiteTiger().decide(0, s, c, m))
        del c[29]
        # Seeing the bar before the officer's airborne pose is not an attempt.
        control = route.WhiteTiger()
        m[28]["vertical_offset"] = -12
        self.assertIsNone(control.decide(0, s, c, m))
        m[28]["vertical_offset"] = -94
        self.assertEqual(control.decide(4, s, c, m)[0], route.D)
        s["players"][2] = {}
        self.assertIsNone(route.WhiteTiger().decide(0, s, c, m))

    def test_tiger_token_is_not_the_artifact_and_landing_interrupts_selection(self):
        s, c, m, p = self.tiger()
        p.update(hud_item_id="0x0239", selected_slot=1)
        control = route.WhiteTiger()
        self.assertEqual(control.decide(0, s, c, m)[0], route.C)
        p.update(panel_closed=False, open_panel="items")
        self.assertEqual(control.decide(1, s, c, m)[0], 0)
        m[28].update(mode=2, vertical_offset=0)
        self.assertEqual(control.decide(2, s, c, m)[0], route.C)
        self.assertIsNone(control.decide(3, s, c, m))
        s, c, m, p = self.tiger()
        p["item_candidates"].pop()
        self.assertIsNone(route.WhiteTiger().decide(0, s, c, m))

    def test_fence_stops_targeting_archer_on_far_side(self):
        for hero in range(18):
            s, c, m = ridge(hero=hero)
            c[28] = dict(role=47, hp=69)
            m[28] = dict(world_x=590, world_y=81, mode=2)
            self.assertEqual(route.walk(0, s, c, m)[0], RIGHT | A)
            self.assertEqual(route.walk(4, s, c, m)[0], RIGHT)
            self.assertEqual(route.walk(9, s, c, m)[0], RIGHT | A)
            # The timber is tumbling. Stop attacking and climb uphill.
            s["sprites"][1] = (357, 8, 112, 94, 8, 0, 0x78C250)
            self.assertEqual(route.walk(9, s, c, m)[0], RIGHT | UP)

    def test_second_fence_from_upper_edge(self):
        s, c, m = ridge(632, 80)
        s["sprites"][1] = (505, 6, 128, 86, 8, 0, 0x78BF9C)
        self.assertEqual(route.walk(0, s, c, m)[0], DOWN)
        m[36]["world_y"] = 103
        self.assertEqual(route.walk(0, s, c, m)[0], RIGHT | A)
        s["sprites"][0] = (350, 20, 64, 80, 0, 1, 1)
        self.assertEqual(route.walk(0, s, c, m)[0], RIGHT)
        s["sprites"] = []
        self.assertIsNone(route.walk(0, s, c, m))

    def test_catapult_upper_lane_and_clearance(self):
        s, c, m = ridge(815, 137, obstacle=False)
        s["camera"] = dict(x=401, y=0)
        s["sprites"].append((338, 65, 160, 72, 8, 1, 0x77BE8C))
        self.assertEqual(route.walk(0, s, c, m)[0], UP)
        m[36]["world_y"] = 88
        self.assertEqual(route.walk(0, s, c, m)[0], DOWN)
        m[36]["world_y"] = 104
        self.assertEqual(route.walk(0, s, c, m)[0], RIGHT | A)
        s["sprites"][1] = (374, 37, 144, 72, 8, 1, 0x77A268)
        self.assertEqual(route.walk(0, s, c, m)[0], RIGHT | A)
        s["sprites"].pop()
        self.assertEqual(route.walk(0, s, c, m)[0], RIGHT | UP)
        m[36].update(world_x=816, world_y=138)
        self.assertEqual(route.walk(0, s, c, m)[0], UP)
        m[36]["world_y"] = 101
        self.assertEqual(route.walk(0, s, c, m)[0], RIGHT | UP)
        m[36]["world_x"] = 1001
        self.assertIsNone(route.walk(0, s, c, m))

    def test_hands_control_back_on_near_enemy_and_dialogue(self):
        s, c, m = ridge()
        c[28] = dict(role=58, hp=55)
        m[28] = dict(world_x=491, world_y=139, mode=3)
        self.assertIsNone(route.walk(0, s, c, m))
        for field, value in (("chapter_signal", 7), ("phase_byte", 2), ("prompt", "choice"),
                             ("transition", "scroll"), ("boss", {"name": "徐晃"})):
            s, c, m = ridge()
            s[field] = value
            self.assertIsNone(route.walk(0, s, c, m))

    def test_only_solo_active_grounded_hero(self):
        s, c, m = ridge()
        s["players"][2] = dict(character_id=1)
        self.assertIsNone(route.walk(0, s, c, m))
        for change in (dict(mode=8), dict(vertical_offset=-12), dict(world_y=None)):
            s, c, m = ridge()
            m[36].update(change)
            self.assertIsNone(route.walk(0, s, c, m))
        c[36]["role"] = 29
        self.assertIsNone(route.walk(0, s, c, m))


if __name__ == "__main__":
    unittest.main()
