"""The R sword trial must not grant a new move to a different weapon or hero."""
import unittest

if __package__:
    from . import solo_redblade as blade
    from .close_guard import Strike
    from .live_solo import Pilot
    from .solo_reserve import Reserve, banking, items
    from .solo_zuoci import ZuoCi
    from .test_solo_reserve import room
    from .pgm import A, B, C, D, LEFT, RIGHT, DOWN
else:
    import solo_redblade as blade
    from close_guard import Strike
    from live_solo import Pilot
    from solo_reserve import Reserve, banking, items
    from solo_zuoci import ZuoCi
    from test_solo_reserve import room
    from pgm import A, B, C, D, LEFT, RIGHT, DOWN


def sword(gap=60, bars=1):
    s, c, m, p = room()
    s.update(timer_hint=64, section_signal=6)
    s["boss"]["hp_pixels"] = c[28]["hp"]
    p.update(weapon_id_hint=blade.RED, gauge_full=bars, inventory_slot_count=2)
    p["item_candidates"].append(dict(id=blade.FIRE, count=1, slot=2))
    m[28].update(world_x=m[36]["world_x"]+gap, world_y=m[36]["world_y"]+3)
    return s, c, m, p


class RedBlade(unittest.TestCase):
    def test_reconsider_only_a_new_frontal_guard_with_an_airborne_tiger_behind(self):
        s, c, m, p = sword()
        plan = 50, Strike(1, 55, LEFT | C, 8, "近身", 25), 80
        s.update(boss=None, phase_byte=4)
        p.update(character_id=14, center_x=40, lives_with_current=1)
        c[36].update(role=16, form=16)
        c[28].update(role=55, form=55)
        c[29] = dict(role=68, form=68, hp=130)
        m[28].update(world_x=145, world_y=160, mode=3, vertical_offset=0)
        m[29] = dict(world_x=360, world_y=162, vertical_offset=-23, mode=6)
        s["sprites"].append([90, 116, 240, 71, 13, 1, 0x53C8C9])
        s["enemies"].append(dict(slot=2, sprite_index=2, shape=0x53C8C9))
        self.assertTrue(blade.flanked(50, s, c, m, plan))
        self.assertFalse(blade.flanked(51, s, c, m, plan))
        self.assertFalse(blade.flanked(50, s, c, m, None))
        for values in (dict(mode=3), dict(world_y=198), dict(vertical_offset=0),
                       dict(world_x=132), dict(world_x=470), dict(world_x=None)):
            self.assertFalse(blade.flanked(50, s, c, {**m, 29: dict(m[29], **values)}, plan))
        for values in (dict(hp=0), dict(role=55), dict(form=55)):
            self.assertFalse(blade.flanked(50, s, {**c, 29: dict(c[29], **values)}, m, plan))
        for values in (dict(players={1: p, 2: p}), dict(pause_combat=True), dict(enemies=[])):
            self.assertFalse(blade.flanked(50, dict(s, **values), c, m, plan))
        self.assertFalse(blade.flanked(50, s, {**c, 36: dict(c[36], hp=24)}, m, plan))
        s["sprites"][2][5] = 0
        self.assertFalse(blade.flanked(50, s, c, m, plan))
        m[29]["world_x"], m[28]["world_x"], p["center_x"] = 10, 195, 409
        plan = 52, Strike(1, 55, RIGHT | C, 8, "近身", 25), 80
        self.assertTrue(blade.flanked(52, s, c, m, plan))

    def test_lamp_at_bridge_does_not_spend_last_bar_or_target_soldiers(self):
        s, c, m, p = sword(99, 2)
        s.update(camera={"x": 600}, phase_byte=0, boss=dict(name="孟优", slot=1, hp_pixels=700))
        p.update(character_id=14, position_valid=True, panel_closed=True)
        c[36].update(role=16, form=16)
        c[28].update(role=42, form=42, hp=700)
        m[28].update(mode=8, world_x=899, world_y=179, vertical_offset=0)
        m[36].update(mode=2, world_x=800, world_y=187, vertical_offset=0)
        self.assertTrue(banking(s, c, p, "R"))
        self.assertTrue(blade.lamp_window(s, c, m, p))
        for values in (dict(gauge_full=1), dict(gauge_full=None), dict(open_panel="items"),
                       dict(character_id=5), dict(weapon_id_hint="0x024D"), dict(position_valid=False)):
            self.assertFalse(blade.lamp_window(s, c, m, dict(p, **values)))
        for key, value in (("phase_byte", 4), ("transition", True), ("boss", {"name": "孟优"}),
                           ("players", {1: p, 2: p}), ("camera", {"x": 0})):
            self.assertFalse(blade.lamp_window(dict(s, **{key: value}), c, m, p))
        for values in (dict(hp=695), dict(role=45), dict(form=45)):
            self.assertFalse(blade.lamp_window(s, {**c, 28: dict(c[28], **values)}, m, p))
        for values in (dict(world_y=213), dict(world_x=590), dict(vertical_offset=-41), dict(mode=1)):
            self.assertFalse(blade.lamp_window(s, c, {**m, 28: dict(m[28], **values)}, p))

    def test_require_consistent_red_sword_but_allow_starting_fan_to_be_dropped(self):
        s, c, m, p = sword()
        self.assertTrue(blade.held(s, p, c[36]))
        spare = p["item_candidates"][1]
        for code in (blade.RED, "0x0248", "0x0261"):
            spare["id"] = code
            self.assertFalse(blade.held(s, p, c[36]))
        spare["id"] = blade.FIRE
        p["inventory_slot_count"] = 3
        self.assertFalse(blade.held(s, p))
        p["item_candidates"].append(dict(id=blade.ICE, count=1, slot=3))
        self.assertTrue(blade.held(s, p))
        for bad in (dict(character_id=15), dict(weapon_id_hint=None), dict(form_hint=3),
                    dict(lives_with_current=0), dict(weapon_id_hint=blade.FIRE)):
            self.assertFalse(blade.held(s, dict(p, **bad)))
        self.assertFalse(blade.held(dict(s, players={1: p, 2: p}), p))
        self.assertFalse(blade.held(s, p, dict(c[36], role=16, form=16)))

    def test_both_strategists_with_no_spare_and_no_item(self):
        s, c, m, p = sword(127, 2)
        p.update(item_candidates=[], inventory_slot_count=0)
        for who, role, move in ((5, 5, LEFT), (14, 16, DOWN)):
            p.update(character_id=who)
            c[36].update(role=role, form=role)
            self.assertTrue(blade.held(s, p, c[36]))
            self.assertTrue(banking(dict(s, phase_byte=4), c, p, "R"))
            q = ZuoCi()
            self.assertEqual(q.decide(0, s, c, m)[0], move)
            self.assertIn("赤峰剑", q.decide(1, s, c, m)[1])
            p.update(weapon_id_hint=blade.FIRE)
            self.assertIsNone(q.decide(2, s, c, m))
            self.assertIsNone(q.cast)
            p.update(weapon_id_hint=blade.RED)

    def test_bank_before_crane_but_not_after_arrival_or_if_critical(self):
        s, c, m, p = sword()
        for phase, expected in ((0, True), (4, True), (2, False), (8, False)):
            self.assertEqual(banking(dict(s, phase_byte=phase), c, p, "R"), expected)
        c.pop(28)
        self.assertTrue(banking(s, c, p, "R"))
        p["lives_with_current"] = 1
        c[36]["hp"] = 21
        self.assertFalse(banking(s, c, p, "R"))

    def test_extend_only_visible_pickup_with_capacity_and_clear_lane(self):
        s, c, m, p = sword()
        p.update(inventory_slot_count=1, item_candidates=[dict(id=blade.FIRE, count=1, slot=1)])
        d = dict(item_id=items.WATER, center_x=39, lane_y=170, kind="inventory", world_x=1502, world_y=162)
        s.update(phase_byte=4, section_signal=4, boss=None, drops=[d])
        action = Pilot(mode="R")
        action.loot = ((items.WATER, 1502, 162), 100)
        self.assertEqual(action._take(216, s, p, [])[0] & LEFT, LEFT)
        for change in (dict(timer_hint=7), dict(section_signal=3), dict(edge_attacks=[{}]),
                       dict(boss={1: 2}), dict(hit_lanes=[{}]), dict(transition=True)):
            self.assertIsNone(action._take(216, dict(s, **change), p, []))
        self.assertIsNone(action._take(216, s, p, [dict(center_x=126, lane_y=166)]))
        self.assertIsNone(action._take(288, s, p, []))
        p["inventory_slot_count"] = 8
        p["spent_seals"] = [{}]*7
        self.assertIsNone(action._take(216, s, p, []))

    def test_water_is_limited_to_grounded_zero_meter_and_a_safe_distant_crane(self):
        s, c, m, p = sword(202, 0)
        self.assertEqual(Reserve().decide(0, s, c, m)[0], D)
        for change in (dict(timer_hint=7), dict(hit_lanes=[{}]), dict(edge_attacks=[{}]),
                       dict(position_suspended=True), dict(boss=dict(s["boss"], hp_pixels=545))):
            key = Reserve().decide(0, dict(s, **change), c, m)
            self.assertNotEqual(key and key[0], D)
        for dx in (80, 165):
            m[28]["world_x"] = m[36]["world_x"]+dx
            self.assertIsNone(Reserve().decide(0, s, c, m))
        m[28]["world_x"] += 55
        c[30], m[30] = dict(hp=11, role=65), dict(m[36])
        self.assertIsNone(Reserve().decide(0, s, c, m))

    def test_ordinary_kongming_does_not_open_a_wheel_against_the_crane(self):
        s, c, m, p = sword(202, 0)
        p.update(selected_slot=2, hud_item_id=blade.FIRE)
        take = Reserve()
        for f in range(180):
            self.assertIsNone(take.decide(f, s, c, m))
        p.update(selected_slot=1, hud_item_id=items.WATER)
        self.assertEqual(take.decide(180, s, c, m)[0], D)
        for change in (dict(timer_hint=7), dict(hit_lanes=[{}]), dict(transition=True)):
            result = Reserve().decide(180, dict(s, **change), c, m)
            self.assertNotEqual(result and result[0], D)

    def test_crane_wheel_opener_still_works_with_other_weapons(self):
        for hint in (blade.ICE, "0x0254"):
            s, c, m, p = sword(301, 0)
            p.update(weapon_id_hint=hint, selected_slot=2, hud_item_id=blade.FIRE)
            if hint == "0x0254":
                p.update(character_id=8)
                c[36].update(role=9, form=9)
            self.assertEqual(Reserve().decide(0, s, c, m)[0], C)

    def test_wheel_closes_without_spending_on_stale_hint_or_new_threat(self):
        for change in ("hand", "enemy", "meter", "count"):
            s, c, m, p = sword(202, 0)
            p.update(selected_slot=2, hud_item_id=blade.FIRE, hud_item_count=1)
            # The strategist still uses the wheel. Ordinary Kongming may
            # drink from a ready HUD only, as tested separately.
            p.update(character_id=14)
            c[36].update(role=16, form=16)
            take = Reserve()
            self.assertEqual(take.decide(0, s, c, m)[0], C)
            p.update(selected_slot=1, panel_closed=True, hud_item_id=items.WATER)
            if change == "hand":
                p["weapon_id_hint"] = blade.ICE
            if change == "enemy":
                m[28]["world_x"] = m[36]["world_x"]+49
            if change == "meter":
                p["gauge_full"] = 1
            if change == "count":
                p["item_candidates"][0]["count"] = 2
            value = take.decide(1, s, c, m)
            self.assertNotEqual(value and value[0], D)

    def test_level_pass_charge_near_a_and_jump_require_flying_boss(self):
        s, c, m, p = sword()
        self.assertEqual(ZuoCi().decide(0, s, c, m), (LEFT, "赤峰剑落雷术对空"))
        s, c, m, p = sword(45, 0)
        self.assertEqual(ZuoCi().decide(0, s, c, m)[0], A)
        s, c, m, p = sword(60, 0)
        self.assertEqual(ZuoCi().decide(0, s, c, m)[0], B)
        for dx, bars in ((78, 0), (135, 1)):
            s, c, m, p = sword(dx, bars)
            self.assertIsNone(ZuoCi().decide(0, s, c, m))
        s, c, m, p = sword(83, 1)
        m[28].update(vertical_offset=-60)
        self.assertIsNone(ZuoCi().decide(0, s, c, m))
        m[28].update(vertical_offset=-85)
        c[30], m[30] = dict(hp=11, role=53), dict(m[36])
        self.assertIsNone(ZuoCi().decide(0, s, c, m))

    def test_abort_turn_or_cast_after_losing_target_weapon_or_observation(self):
        for change in ("weapon", "hp", "panel", "actor", "threat", "self", "z"):
            s, c, m, p = sword()
            ai = ZuoCi()
            self.assertEqual(ai.decide(0, s, c, m)[0], LEFT)
            if change == "weapon":
                p["weapon_id_hint"] = blade.ICE
            elif change == "hp":
                c[28]["hp"] = 1
            elif change == "panel":
                s["boss"]["slot"] = 2
            elif change == "actor":
                c[28]["form"] = 65
            elif change == "threat":
                s["hit_lanes"] = [{}]
            elif change == "self":
                c[36]["hp"] -= 2
            else:
                m[28]["vertical_offset"] = 0
            self.assertIsNone(ai.decide(1, s, c, m))
            self.assertIsNone(ai.cast)

    def test_hidden_variant_does_not_borrow_lightning_at_close_range(self):
        s, c, m, p = sword()
        p["weapon_id_hint"] = blade.ICE
        self.assertEqual(ZuoCi().decide(0, s, c, m), (LEFT, "落雷术对空"))
        for hand in (None, blade.FIRE, "0x0248", "0x0261"):
            p["weapon_id_hint"] = hand
            self.assertIsNone(ZuoCi().decide(0, s, c, m))
        p.update(character_id=14, weapon_id_hint=blade.RED)
        c[36].update(role=16, form=16)
        self.assertIsNone(ZuoCi().decide(0, s, c, m))


    def test_reject_duplicate_slot_or_unreadable_spare_count(self):
        s, c, m, p = sword()
        for change in (dict(slot=1), dict(slot=3), dict(slot=None), dict(count=None), dict(count=True)):
            p["item_candidates"][1] = dict(dict(id=blade.FIRE, count=1, slot=2), **change)
            self.assertFalse(blade.held(s, p))
        p["item_candidates"] = [dict(id=blade.FIRE, count=1, slot=1), dict(id=blade.FIRE, slot=2)]
        self.assertFalse(blade.held(s, p))

    def test_valid_stack_allows_one_use_but_does_not_override_wrong_hud(self):
        s, c, m, p = sword(220, 0)
        p["item_candidates"][0]["count"] = 2
        p.update(hud_item_count=2)
        self.assertEqual(Reserve().decide(0, s, c, m)[0], D)
        p.update(hud_item_count=1)
        choice = Reserve().decide(0, s, c, m)
        self.assertNotEqual(choice and choice[0], D)
        p.update(hud_item_count=2)
        c[28].update(hp=130)
        s["boss"]["hp_pixels"] = 130
        self.assertIsNone(Reserve().decide(0, s, c, m))

    def test_wrong_target_and_paper_stop_cast(self):
        s, c, m, p = sword(72, 2)
        s["sprites"].append((159, 92, 32, 19, 7, 0, 0x5E38F7))
        self.assertIsNone(ZuoCi().decide(0, s, c, m))
        s["sprites"].pop()
        s["boss"]["hp_pixels"] -= 1
        self.assertIsNone(ZuoCi().decide(0, s, c, m))
