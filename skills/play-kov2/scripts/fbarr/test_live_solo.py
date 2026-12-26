"""Single-player trials must keep one credit and their own decision history."""
import unittest

if __package__:
    from . import live_solo as solo, reactions
    from .pgm import A, B, LEFT, RIGHT, START, COIN, keymask
    from .test_live_chain import scene
else:
    import live_solo as solo
    import reactions
    from pgm import A, B, LEFT, RIGHT, START, COIN, keymask
    from test_live_chain import scene


class Trial(unittest.TestCase):
    def test_no_join_or_continue(self):
        for role in reactions.PLAYER_ROLES:
            ai = solo.Pilot()
            s, c, m, p, e = scene(role, gap=45)
            self.assertEqual(ai.decide(12, s, c, m), (A,))
            c[36]["hp"] = 0
            self.assertEqual(ai.decide(13, s, c, m), (0,))
            self.assertFalse(ai.chains.active)
            s["players"] = {}
            for f in range(14, 28):
                keys = ai.decide(f, s, c, m)
                self.assertEqual(len(keys), 1)
                self.assertFalse(keymask(keys[0]) & (START | COIN))

    def test_surrender_is_a_separate_choice(self):
        ai = solo.Pilot()
        s, c, m, p, e = scene(target=29)
        s["prompt"] = "dialogue"
        self.assertEqual(ai.decide(23, s, c, m), (A,))
        c[28]["hp"] = 1
        self.assertEqual(ai.decide(24, s, c, m), (B,))
        s["prompt"] = "surrender"
        self.assertEqual(ai.decide(25, s, c, m), (B,))
        self.assertTrue(ai.rematch)
        s["choice_marks"] = {"B": 1}
        self.assertEqual(ai.decide(26, s, c, m), (0,))

    def test_never_spend_single_target_technique_on_a_wave(self):
        for role in (2, 13):
            ai = solo.Pilot()
            s, c, m, p, e = scene(role, target=52)
            p.update(weapon_id_hint="0x0242", gauge_full=5)
            self.assertIsNone(ai._meter(10, s, p, c, m, e, [e]))
            e["is_boss"] = True
            s["boss"] = dict(name="步战孟优", slot=1)
            c[28].update(role=45, form=45)
            m[29] = dict(m[28], world_x=185)
            self.assertIsNone(ai._meter(11, s, p, c, m, e, [e, dict(slot=2)]))
            self.assertEqual(ai._meter(12, s, p, c, m, e, [e])[0], LEFT)
            self.assertEqual(ai._meter(16, s, p, c, m, e, [e])[0], RIGHT | B)
            c[36]["hp"] -= 1
            self.assertEqual(ai._meter(17, s, p, c, m, e, [e])[0], 0)
            self.assertFalse(ai.cast)

    def test_recheck_room_and_do_not_resume_previous_attack(self):
        s, c, m, p, e = scene()
        ai = solo.Pilot()
        ai.decide(20, s, c, m)
        self.assertTrue(ai.chains.active)
        s["phase_byte"] = 7
        s["transition"] = True
        self.assertEqual(ai.decide(21, s, c, m), (0,))
        self.assertFalse(ai.chains.active)
        s["transition"] = False
        c[36]["form"] = 1
        self.assertEqual(ai.decide(22, s, c, m), (0,))

    def crowd(self, x=402, y=182, gaps=((-49, 2), (-84, 8))):
        s, c, m, p, e = scene(2, target=58)
        p.update(center_x=x, lane_y=y, lives_with_current=1)
        m[36].update(world_x=x, world_y=y)
        s["enemies"] = []
        for i, (dx, dy) in enumerate(gaps, 1):
            s["enemies"].append(dict(e, slot=i, center_x=x + dx, lane_y=y + dy))
            c[27+i] = dict(c[28])
            m[27+i] = dict(m[28], world_x=x + dx, world_y=y + dy)
        return s, c, m

    def test_reposition_changes_lane_then_comes_inward(self):
        ai = solo.Pilot()
        s, c, m = self.crowd()
        self.assertEqual(ai.decide(0, s, c, m), (solo.UP,))
        self.assertIsNotNone(ai.retreat)
        m[36].update(world_y=146)
        self.assertEqual(ai.decide(1, s, c, m), (LEFT,))
        # Losing visual contact ends the move immediately.
        s["enemies"] = []
        ai.decide(2, s, c, m)
        self.assertIsNone(ai.retreat)
        s, c, m = self.crowd()
        ai.decide(3, s, c, m)
        self.assertIsNone(ai.retreat)
        ai.decide(12, s, c, m)
        self.assertIsNotNone(ai.retreat)

    def test_no_escape_against_one_foe_or_through_a_busier_lane(self):
        for options in (dict(x=237), dict(gaps=((-49, 2),)),
                        dict(y=213, gaps=((-50, -33), (-81, -41)))):
            ai = solo.Pilot()
            s, c, m = self.crowd(**options)
            ai.decide(0, s, c, m)
            self.assertIsNone(ai.retreat)
        for reason in ("boss", "down", "camera", "menu"):
            ai = solo.Pilot()
            s, c, m = self.crowd()
            if reason == "boss":
                s["boss"] = {"name": "曹仁", "slot": 1}
            elif reason == "down":
                m[29]["mode"] = 8
            elif reason == "camera":
                s["camera"].pop("y")
            else:
                s["players"][1]["open_panel"] = "items"
            ai.decide(0, s, c, m)
            self.assertIsNone(ai.retreat)

    def test_do_not_interrupt_earlier_supply_collection_to_cross_the_screen(self):
        ai = solo.Pilot()
        s, c, m = self.crowd()
        s["players"][1].update(lives_with_current=2, inventory_slot_count=0)
        s["drops"] = [dict(kind="inventory", item_id=solo.items.FIRE,
                           name="火焰弹", center_x=384, lane_y=182)]
        ai.decide(0, s, c, m)
        self.assertIsNone(ai.retreat)
        self.assertEqual(ai.labels[1], "拾取火焰弹")

    def test_both_sun_quan_forms_react_further_from_the_wall(self):
        for role in (9, 20, 0, 2, 11, 13):
            ai = solo.Pilot()
            s, c, m = self.crowd(x=351)
            c[36].update(role=role, form=role)
            s["players"][1]["character_id"] = reactions.PLAYER_ROLES.index(role)
            ai.decide(0, s, c, m)
            self.assertEqual(ai.retreat is not None, role in (9, 20))

    def test_ba_sun_quan_holds_the_middle_unless_forced_to_a_boundary(self):
        for role in (9, 20):
            ai = solo.Pilot()
            s, c, m = self.crowd(x=225, y=174, gaps=((-57, 2), (88, 8), (-115, 13)))
            c[36].update(role=role, form=role)
            s["players"][1]["character_id"] = reactions.PLAYER_ROLES.index(role)
            ai.decide(0, s, c, m)
            self.assertEqual(ai.retreat is None, role == 20)

    def test_pincers_and_guard_take_priority_over_attacking(self):
        s, c, m = self.crowd(x=225, y=174, gaps=((-57, 2), (88, 8), (-115, 13)))
        ai = solo.Pilot()
        self.assertEqual(ai.decide(0, s, c, m), (solo.UP,))
        ai.guard_keys = {1: LEFT | solo.C}
        ai.guard.reasons[1] = "近身迎击"
        self.assertEqual(ai._act(1, s, c, m), (LEFT | solo.C, "近身迎击"))
        s["transition"] = "scene"
        self.assertEqual(ai.decide(1, s, c, m), (0,))

    def test_reserve_the_first_bar_when_healthy(self):
        s, c, m, p, e = scene()
        ai = solo.Pilot()
        p["gauge_full"] = 1
        e["is_boss"] = True
        s["boss"] = dict(name="步战孟优", slot=1)
        self.assertIsNone(ai._meter(11, s, p, c, m, e, [e]))
        c[36]["hp"] = 18
        self.assertIsNotNone(ai._meter(12, s, p, c, m, e, [e]))


if __name__ == "__main__":
    unittest.main()
