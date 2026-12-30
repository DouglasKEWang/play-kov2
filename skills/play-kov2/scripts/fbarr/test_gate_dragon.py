"""Reserve the last spear's Azure Dragon for a safe opening at Nanjun."""
import unittest

if __package__:
    from .live_gate_dragon import AZURE, GateDragon
    from .pgm import B, D, DOWN, LEFT, RIGHT, UP
else:
    from live_gate_dragon import AZURE, GateDragon
    from pgm import B, D, DOWN, LEFT, RIGHT, UP


def scene(direction=1):
    p = dict(position_valid=True, panel_closed=True, sprite_index=0, character_id=11,
             weapon_id_hint="0x0243", lives_with_current=1, gauge_full=0, hp_pixels=27,
             inventory_slot_count=1, selected_slot=1, hud_item_id=AZURE, hud_item_count=1,
             item_candidates=[dict(id=AZURE, slot=1, count=1)])
    s = dict(chapter=5, chapter_signal=7, phase_byte=0, section_signal=1,
             boss=dict(name="周泰", slot=1), players={2: p}, pause_combat=False,
             sprites=[[0, 0, 0, 0, 0, int(direction < 0)]])
    c = {28: dict(role=36, form=36, hp=570), 37: dict(role=13, form=13, hp=27)}
    m = {28: dict(world_x=1200+direction*229, world_y=218, vertical_offset=-76, mode=8),
         37: dict(world_x=1200, world_y=223, vertical_offset=0, mode=2)}
    return s, c, m


def paid(direction=1):
    s, c, m = scene(direction)
    obj = GateDragon()
    obj.poll(50, s, c, m)
    s["players"][2].update(gauge_full=5, item_candidates=[], inventory_slot_count=0)
    s["effects"] = {"artifact_counters": {AZURE: 25}}
    obj.poll(51, s, c, m)
    return obj, s, c, m


def spent(direction=1):
    obj, s, c, m = paid(direction)
    s.update(effects={}, section_signal=2)
    s["players"][2]["gauge_full"] = 0
    c[30] = dict(role=53, form=53, hp=32)
    m[30] = dict(world_x=1200+direction*120, world_y=225, vertical_offset=0, mode=3)
    m[28].update(world_x=1200-direction*355, mode=3, vertical_offset=-65)
    return obj, s, c, m


class GateDragonTest(unittest.TestCase):
    def test_only_the_correct_survivor_and_room(self):
        for key, value in (("chapter", 4), ("section_signal", 3), ("chapter_signal", 8),
                           ("phase_byte", 1), ("prompt", "dialogue"), ("transition", True),
                           ("second_boss", True), ("exit_hint", True), ("position_suspended", True),
                           ("boss", {"name": "甘宁", "slot": 1}), ("chests", [{}])):
            s, c, m = scene()
            s[key] = value
            self.assertIsNone(GateDragon().poll(15, s, c, m))
        for key, value in (("character_id", 5), ("weapon_id_hint", "0x0242"), ("lives_with_current", 2),
                           ("gauge_full", 1), ("form_hint", "曹仁"), ("open_panel", "items")):
            s, c, m = scene()
            s["players"][2][key] = value
            self.assertIsNone(GateDragon().poll(15, s, c, m))
        for k in (36, 38, 39):
            s, c, m = scene()
            c[k] = {"hp": 20}
            self.assertIsNone(GateDragon().poll(15, s, c, m))
        s, c, m = scene()
        self.assertIsNone(GateDragon().poll(15, s, c, m, busy=True))

    def test_hold_until_supplies_are_spent_and_the_lane_is_clear(self):
        for item in ("0x0218", "0x0223"):
            s, c, m = scene()
            p = s["players"][2]
            p["inventory_slot_count"] = 2
            p["item_candidates"].append(dict(slot=2, id=item, count=1))
            self.assertIsNone(GateDragon().poll(21, s, c, m))
        for change in (dict(world_x=1375), dict(vertical_offset=-30), dict(mode=3)):
            s, c, m = scene()
            m[28].update(change)
            self.assertIsNone(GateDragon().poll(21, s, c, m))
        s, c, m = scene()
        c[29] = dict(role=53, form=53, hp=25)
        self.assertIsNone(GateDragon().poll(21, s, c, m))
        m[29] = dict(world_x=996, world_y=214, mode=2, vertical_offset=0)
        self.assertIsNone(GateDragon().poll(21, s, c, m))
        m[29]["mode"] = 8
        self.assertEqual(GateDragon().poll(21, s, c, m)[0], D)

    def test_live_slot_and_count_then_verify_debit_and_artifact(self):
        for key, value in (("selected_slot", 2), ("hud_item_count", 2), ("hud_item_id", "0x022D")):
            s, c, m = scene()
            s["players"][2][key] = value
            self.assertNotEqual(GateDragon().poll(8, s, c, m)[0], D)
        for start in (7, 26000):
            s, c, m = scene()
            obj = GateDragon()
            self.assertEqual(obj.poll(start, s, c, m)[0], D)
            self.assertEqual(obj.poll(start+1, s, c, m)[0], 0)
            s["players"][2].update(item_candidates=[], inventory_slot_count=0)
            self.assertEqual(obj.poll(start+2, s, c, m)[0], 0)
            self.assertFalse(obj.confirmed)
        obj, s, c, m = paid()
        self.assertTrue(obj.confirmed)

    def test_release_before_moving_if_target_turns_or_meter_drops(self):
        for sign in (-1, 1):
            for reason in ("side", "meter", "lane", "distance", "hurt"):
                obj, s, c, m = paid(sign)
                m[28].update(world_x=1200+60*sign, vertical_offset=0, mode=2)
                for f in range(52, 56):
                    self.assertEqual(obj.poll(f, s, c, m)[0], LEFT if sign > 0 else RIGHT)
                if reason == "side":
                    m[28]["world_x"] = 1200-55*sign
                elif reason == "meter":
                    s["players"][2]["gauge_full"] = 2
                elif reason == "lane":
                    m[28]["world_y"] += 50
                elif reason == "distance":
                    m[28]["world_x"] += sign*110
                else:
                    c[37]["hp"] -= 1
                self.assertEqual(obj.poll(56, s, c, m)[0], 0)

    def test_no_receipt_no_attack_and_no_repeat(self):
        s, c, m = scene()
        obj = GateDragon()
        self.assertEqual(obj.poll(20, s, c, m)[0], D)
        s["effects"] = {"artifact_counters": {AZURE: 25}}
        for f in range(21, 57):
            self.assertEqual(obj.poll(f, s, c, m)[0], 0)
        self.assertIsNone(obj.poll(57, s, c, m))
        self.assertFalse(obj.confirmed)
        self.assertTrue(obj.attempted)

    def test_improper_approach_or_interruption(self):
        obj, s, c, m = spent()
        m[28].update(world_x=1290, vertical_offset=0)
        self.assertIsNone(obj.poll(52, s, c, m))  # Front foe is already close
        m[28]["world_x"] = 1450
        self.assertEqual(obj.poll(53, s, c, m)[0], UP)
        s["transition"] = True
        self.assertIsNone(obj.poll(54, s, c, m))
        self.assertIsNone(obj.step)
        self.assertFalse(obj.spent)
        obj, s, c, m = paid()
        s.pop("sprites")
        self.assertIsNone(obj.poll(52, s, c, m))

    def test_far_intercept_and_offscreen_jump_recheck(self):
        for sign in (-1, 1):
            obj, s, c, m = paid(sign)
            m[28].update(mode=3, vertical_offset=0)
            self.assertEqual(obj.poll(52, s, c, m)[0], DOWN)
            self.assertIsNone(obj.poll(53, s, c, m, busy=True))
            self.assertIsNone(obj.order)
            obj, s, c, m = spent(sign)
            s["boss"]["slot"] = None
            self.assertEqual([obj.poll(f, s, c, m)[0] for f in (52, 53, 54)],
                             [B, B, UP | (LEFT if sign > 0 else RIGHT)])
            c[30]["hp"] = 0
            self.assertEqual(obj.poll(55, s, c, m)[0], 0)

    def test_retreat_from_two_same_side_troops_after_launch(self):
        for sign in (-1, 1):
            obj, s, c, m = spent(sign)
            s["section_signal"] = 1
            m[28].update(world_x=1200+sign*250, mode=8, vertical_offset=-100)
            m[30].update(world_x=1200+sign*260, mode=2)
            self.assertIsNone(obj.poll(52, s, c, m))
            c[29] = dict(role=53, form=53, hp=16)
            m[29] = dict(world_x=1200-sign*290, world_y=198, mode=2, vertical_offset=0)
            self.assertIsNone(obj.poll(53, s, c, m))
            m[29]["world_x"] = 1200+sign*290
            self.assertEqual(obj.poll(54, s, c, m)[0], UP | (LEFT if sign > 0 else RIGHT))
            c[37]["hp"] -= 1
            self.assertEqual(obj.poll(55, s, c, m)[0], 0)
            self.assertIsNone(obj.retreat)
            self.assertIsNone(obj.poll(56, s, c, m))

    def test_close_dive_waits_for_descent_then_yields(self):
        for sign in (-1, 1):
            obj, s, c, m = spent(sign)
            s["section_signal"] = 1
            m[28].update(world_x=1200+sign*95, mode=3, vertical_offset=-95)
            self.assertIsNone(obj.poll(52, s, c, m))
            m[28]["vertical_offset"] = -102
            self.assertIsNone(obj.poll(53, s, c, m))
            m[28]["vertical_offset"] = -90
            self.assertEqual(obj.poll(54, s, c, m)[0], DOWN)
            self.assertIsNone(obj.poll(55, s, c, m, busy=True))
            self.assertIsNone(obj.slip)
            m[28]["world_x"] = 1200+sign*260
            self.assertIsNone(obj.poll(56, s, c, m))
            m[28]["vertical_offset"] = -80
            self.assertIsNone(obj.poll(57, s, c, m))

    def test_pincer_keeps_the_escape_line_until_side_change(self):
        for sign in (-1, 1):
            obj, s, c, m = spent(-sign)
            m[28].update(world_x=1200+sign*60, world_y=227, vertical_offset=0, mode=3)
            self.assertIsNone(obj.poll(52, s, c, m))
            m[28]["world_y"] = 245
            m[30]["mode"] = 2
            self.assertIsNone(obj.poll(53, s, c, m))
            m[30]["mode"] = 3
            c[29], m[29] = dict(c[30]), dict(m[30])
            self.assertIsNone(obj.poll(54, s, c, m))
            c[29]["hp"] = 0
            expected = UP | (RIGHT if sign > 0 else LEFT)
            self.assertEqual(obj.poll(55, s, c, m)[0], expected)
            self.assertEqual(obj.poll(56, s, c, m)[0], expected)
            m[28]["world_x"] = 1200-sign*10
            self.assertEqual(obj.poll(57, s, c, m)[0], 0)
            self.assertIsNone(obj.step)

    def test_step_when_both_enemies_attack_from_one_side(self):
        obj, s, c, m = spent()
        m[28].update(world_x=1450, vertical_offset=0)
        self.assertEqual(obj.poll(52, s, c, m)[0], UP)
        m[28]["world_x"] = 960
        self.assertEqual(obj.poll(53, s, c, m)[0], 0)
        self.assertIsNone(obj.step)
        self.assertIsNone(GateDragon().poll(54, s, c, m))


if __name__ == "__main__":
    unittest.main()
