"""6/2. Check the crane, inventory and safety again when the wheel closes."""
import unittest

if __package__:
    from .solo_reserve import GateRecovery, HerbRecovery, Reserve, WEILINGXIAN, banking, items, ShoreSupply
    from .solo_counsel import Counsel
    from .test_live_chain import scene
    from .pgm import C, D
else:
    from solo_reserve import GateRecovery, HerbRecovery, Reserve, WEILINGXIAN, banking, items, ShoreSupply
    from solo_counsel import Counsel
    from test_live_chain import scene
    from pgm import C, D


def room():
    s, c, m, p, e = scene(5, target=44)
    s.update(chapter=6, chapter_signal=6, phase_byte=2, pause_combat=False,
             boss=dict(name="左慈", slot=1))
    p.update(panel_closed=True, hud_item_id=items.WATER, hud_item_count=1,
             selected_slot=1, inventory_slot_count=1, weapon_id_hint="0x024D",
             gauge_full=0, item_candidates=[dict(slot=1, id=items.WATER, count=1)])
    c[28].update(role=44, form=44, hp=546)
    m[28].update(world_x=m[36]["world_x"]+201, world_y=m[36]["world_y"]+8,
                 mode=2, vertical_offset=-85)
    return s, c, m, p


class RiverPearl(unittest.TestCase):
    def start(self):
        s, c, m, p, enemy = scene(5, target=55)
        s.update(chapter=6, chapter_signal=6, phase_byte=4, section_signal=3,
                 timer_hint=42, pause_combat=False,
                 drops=[dict(item_id=items.WATER, kind="inventory", center_x=39, lane_y=214)])
        s["sprites"][0][5] = 1
        p.update(panel_closed=True, center_x=374, lane_y=208, weapon_id_hint="0x0262",
                 spent_seals=[dict(slot=2, id="0x0230", count=0)], gauge_full=2,
                 inventory_slot_count=8, item_candidates=[
                     dict(slot=i, id=code, count=2 if i == 1 else 1) for i, code in
                     enumerate(("0x022C", None, "0x021E", "0x023A", "0x0226", "0x021F",
                                ShoreSupply.PEARL, "0x0223"), 1) if code])
        m[36].update(world_x=1392, world_y=214)
        m[28].update(world_x=1106, world_y=174)
        c[28].update(hp=77)
        return s, c, m, p

    def aim(self, action, s, c, m, p):
        self.assertEqual(action.decide(1, s, c, m)[0], C)
        for f in range(2, 14):
            self.assertEqual(action.decide(f, s, c, m)[0], 0)
        p.update(hud_item_id=ShoreSupply.PEARL, hud_item_count=1, selected_slot=7)
        m[28].update(world_x=1228, world_y=203)

    def test_same_visible_soldier_single_gold_pearl_then_prepare_water_on_shore(self):
        s, c, m, p = self.start()
        action = ShoreSupply()
        self.aim(action, s, c, m, p)
        self.assertEqual(action.decide(14, s, c, m)[0], D)
        self.assertIsNone(action.decide(15, s, c, m))
        s.update(timer_hint=11, enemies=[], drops=[])
        c[28]["hp"] = 0
        p.update(center_x=303)
        # The throw alone is not proof of consumption.
        self.assertIsNone(action.decide(16, s, c, m))
        p["item_candidates"][-2].update(id=items.WATER)
        self.assertEqual(action.decide(17, s, c, m)[0], C)
        p.update(hud_item_id=items.WATER)
        for f in range(18, 36):
            self.assertNotEqual((action.decide(f, s, c, m) or (0,))[0], D)
        self.assertTrue(action.prepared)

    def test_no_turn_when_no_live_facing_target_capacity_or_safe_water(self):
        for change in ("missing", "near", "behind", "edge", "fuller", "water", "incomplete",
                       "timer", "clipped", "wrong", "offscreen", "busy", "team", "ruler"):
            s, c, m, p = self.start()
            if change == "missing":
                s["drops"] = []
            elif change == "near":
                m[28]["world_x"] = 1350
            elif change == "behind":
                s["sprites"][0][5] = 0
            elif change == "edge":
                p.update(center_x=419)
            elif change == "fuller":
                p["item_candidates"][-2].update(count=2)
            elif change == "water":
                p["item_candidates"][0].update(id=items.WATER)
            elif change == "incomplete":
                p["spent_seals"] = []
            elif change == "timer":
                s["timer_hint"] = 5
            elif change == "clipped":
                s["drops"][0].update(lane_y=224)
            elif change == "wrong":
                p["weapon_id_hint"] = "0x024D"
            elif change == "offscreen":
                s["enemies"] = []
            elif change == "team":
                s["players"][2] = dict(p)
            elif change == "ruler":
                s["boss"] = dict(slot=2, name="孙权")
            self.assertIsNone(ShoreSupply().decide(1, s, c, m, blocked=change == "busy"), change)

    def test_no_d_on_target_turn_different_hud_hit_or_control_gap(self):
        for change in ("gap", "slot", "different", "target", "lane", "hit", "unknown",
                       "form", "death", "blocked", "orb", "missing", "stale"):
            s, c, m, p = self.start()
            action = ShoreSupply()
            self.aim(action, s, c, m, p)
            if change == "slot":
                p.update(selected_slot=8)
            elif change == "different":
                p.update(hud_item_id="0x022C")
            elif change == "target":
                c[28].update(role=68)
            elif change == "lane":
                m[28]["world_y"] += 50
            elif change == "hit":
                c[36]["hp"] -= 14
            elif change == "unknown":
                m[28]["world_x"] = None
            elif change == "form":
                c[36]["form"] = 61
            elif change == "death":
                p["lives_with_current"] -= 1
            elif change == "orb":
                s["hit_lanes"] = [{}]
            elif change == "missing":
                s["drops"] = []
            elif change == "stale":
                s["enemies"] = []
            self.assertNotEqual((action.decide(15 if change == "gap" else 14, s, c, m,
                                               blocked=change == "blocked") or (0,))[0], D, change)
            self.assertIsNone(action.thrown)

    def expert(self):
        s, c, m, p = self.start()
        s.update(section_signal=5, camera=dict(x=1600, y=0))
        s["drops"][0].update(center_x=422, lane_y=208)
        p.update(character_id=17, weapon_id_hint="0x0254", center_x=314, lane_y=200,
                 spent_seals=[dict(slot=1, id="0x0230", count=0)],
                 item_candidates=[dict(slot=i, id=code, count=2 if i == 4 else 1)
                                  for i, code in enumerate(("0x021E", "0x0227", "0x022D", "0x021C",
                                                            "0x022C", "0x022B", ShoreSupply.PEARL), 2)])
        c[36].update(role=20, form=20)
        c[28].update(role=56, form=56, hp=23)
        m[36].update(world_x=1333, world_y=205)
        m[28].update(world_x=1056, world_y=215)
        return s, c, m, p

    def aim_spear(self, action, s, c, m):
        self.assertEqual(action.decide(1, s, c, m, expert=True)[0], C)
        for f in range(2, 14):
            self.assertEqual(action.decide(f, s, c, m, expert=True)[0], 0)

    def test_expert_spear_tosses_once_with_a_visible_right_bank_bottle(self):
        s, c, m, p = self.expert()
        action = ShoreSupply()
        self.aim_spear(action, s, c, m)
        p.update(hud_item_id=ShoreSupply.PEARL, hud_item_count=1, selected_slot=8)
        m[28].update(world_x=1182, world_y=207)
        self.assertEqual(action.decide(14, s, c, m, expert=True)[0], D)
        self.assertIsNone(action.decide(15, s, c, m, expert=True))
        # Regular pickup and the crane routine retain control over the new bottle.
        p["item_candidates"][-1].update(id=items.WATER)
        s.update(enemies=[], drops=[], timer_hint=11)
        self.assertIsNone(action.decide(16, s, c, m, expert=True))
        self.assertFalse(action.prepared)

    def test_expert_spear_need_full_bag_right_shore_and_grounded_soldier(self):
        for change in ("normal", "party", "portrait", "wielder", "weapon", "room", "bank",
                       "left", "far", "count", "seal", "space", "stale", "dy", "crew", "back"):
            s, c, m, p = self.expert()
            if change == "party":
                s["players"][2] = dict(p)
            elif change == "portrait":
                p["character_id"] = 8
            elif change == "wielder":
                c[36]["form"] = 9
            elif change == "weapon":
                p["weapon_id_hint"] = "0x0255"
            elif change == "room":
                s["section_signal"] = 4
            elif change == "bank":
                s["camera"]["x"] = 1090
            elif change == "left":
                s["drops"][0]["center_x"] = 39
            elif change == "far":
                m[28]["world_x"] = 1036
            elif change == "count":
                p["item_candidates"][-1]["count"] = 2
            elif change == "seal":
                p["spent_seals"] = []
            elif change == "space":
                p["spent_seals"] = []
                p["inventory_slot_count"] = 7
                for row in p["item_candidates"]:
                    row["slot"] -= 1
            elif change == "stale":
                c[28]["hp"] = 0
            elif change == "dy":
                m[28]["world_y"] += 18
            elif change == "crew":
                s["enemies"].append(dict(s["enemies"][0], slot=2))
            elif change == "back":
                s["sprites"][0][5] = 0
            self.assertIsNone(ShoreSupply().decide(1, s, c, m, expert=change != "normal"), change)

    def test_no_expert_toss_if_target_or_bottle_is_gone_at_close(self):
        for change in ("slot", "target", "bottle", "hit", "danger", "wrong_item", "distance", "mode"):
            s, c, m, p = self.expert()
            action = ShoreSupply()
            self.aim_spear(action, s, c, m)
            p.update(hud_item_id=ShoreSupply.PEARL, hud_item_count=1, selected_slot=8)
            m[28].update(world_x=1182, world_y=207)
            if change == "slot":
                c[29], m[29] = dict(c[28]), dict(m[28])
                s["enemies"][0]["slot"] = 2
            elif change == "target":
                c[28].update(role=68)
            elif change == "bottle":
                s["drops"] = []
            elif change == "hit":
                c[36]["hp"] -= 1
            elif change == "danger":
                s["edge_attacks"] = [{}]
            elif change == "wrong_item":
                p.update(hud_item_id="0x022D")
            elif change == "distance":
                m[28]["world_x"] = 1260
            elif change == "mode":
                m[28]["mode"] = 6
            self.assertNotEqual((action.decide(14, s, c, m, expert=True) or (0,))[0], D, change)
            self.assertIsNone(action.thrown)


class Fan(unittest.TestCase):
    def test_wise_kongming_starts_saving_inside_the_tomb(self):
        s, c, m, p = room()
        p.update(gauge_full=1, lives_with_current=1)
        c[36].update(role=16, form=16, hp=81)
        c[28].update(role=65)
        for phase in (0, 4, 2, 8):
            s.update(phase_byte=phase)
            self.assertEqual(banking(s, c, p), phase == 2)
        s.update(phase_byte=2)
        c[28].update(role=44)
        self.assertFalse(banking(s, c, p))
        p.update(weapon_id_hint=None)
        c[29] = dict(role=65, hp=120)
        self.assertTrue(banking(s, c, p))
        c[36].update(hp=20)
        self.assertFalse(banking(s, c, p))

    def test_no_hidden_spending_before_the_crane(self):
        s, c, m, p = room()
        p.update(gauge_full=2, lives_with_current=2)
        for phase in (0, 4, 2):
            s.update(phase_byte=phase)
            c[28].update(role=65)
            self.assertTrue(banking(s, c, p))
            for name in ("破围", "首领技"):
                self.assertIsNone(Counsel().begin(name, 51, s, c, m))
        c[28].update(role=44)
        self.assertFalse(banking(s, c, p))
        self.assertIsNotNone(Counsel().begin("首领技", 51, s, c, m))
        s.update(phase_byte=8)
        self.assertFalse(banking(s, c, p))
        s.update(phase_byte=4)
        c[36].update(role=29)
        self.assertFalse(banking(s, c, p))
        c[36].update(role=5, hp=19)
        p["lives_with_current"] = 1
        self.assertFalse(banking(s, c, p))

    def test_protect_the_last_bar_only_on_the_selected_spear_route(self):
        for role, mode, wanted in ((1, "N", False), (1, "R", True), (12, "N", True), (12, "R", True)):
            s, c, m, p, e = scene(role, target=41)
            s.update(chapter=3, chapter_signal=3, phase_byte=1, section_signal=4,
                     boss=dict(name="张郃", slot=2))
            c[29] = dict(role=32, hp=270)
            p.update(weapon_id_hint=None, gauge_full=1, inventory_slot_count=0)
            self.assertIs(bool(banking(s, c, p, mode)), wanted)
            for name in ("破围", "首领技"):
                self.assertIs(Counsel(mode).begin(name, 51, s, c, m) is None, wanted)
            p.update(gauge_full=2)
            self.assertFalse(banking(s, c, p, mode))
            p.update(gauge_full=1)
            c[28]["hp"] = 0
            self.assertFalse(banking(s, c, p, mode))

    def test_sun_quan_still_needs_a_flying_target_and_a_clear_line(self):
        for role, portrait in ((9, 8), (20, 17)):
            s, c, m, p = room()
            s.update(timer_hint=62)
            p.update(character_id=portrait, weapon_id_hint="0x0254", lives_with_current=2)
            c[36].update(role=role, form=role)
            self.assertEqual(Reserve().decide(1, s, c, m)[0], D)
            for key, value in (("timer_hint", None), ("timer_hint", 7), ("hit_lanes", [{}]),
                               ("edge_attacks", [{}]), ("position_suspended", True)):
                self.assertIsNone(Reserve().decide(1, dict(s, **{key: value}), c, m))
            for key, value in (("character_id", 7), ("weapon_id_hint", "0x0255"),
                               ("gauge_full", 1), ("lives_with_current", 0)):
                self.assertIsNone(Reserve().decide(1, dict(s, players={1: dict(p, **{key: value})}), c, m))
            c[32] = dict(role=65, hp=120)
            m[32] = dict(m[36])
            self.assertIsNone(Reserve().decide(1, s, c, m))

    def test_confirmed_single_bottle_and_cooldown(self):
        s, c, m, p = room()
        action = Reserve()
        self.assertEqual(action.decide(4, s, c, m)[0], D)
        self.assertIsNone(action.decide(5, s, c, m))

    def test_archer_waits_for_late_pass_and_rechecks_the_fire_bow(self):
        s, c, m, p = room()
        c[36].update(role=14, form=14)
        p.update(character_id=12, weapon_id_hint="0x0246")
        for section in (6, 7, 9):
            s["section_signal"] = section
            self.assertIsNone(Reserve().decide(1, s, c, m))
        s["section_signal"] = 8
        self.assertEqual(Reserve().decide(2, s, c, m)[0], D)
        for change in ("section", "weapon"):
            action = Reserve()
            s["section_signal"] = 8
            p.update(hud_item_id=None, weapon_id_hint="0x0246")
            self.assertEqual(action.decide(3, s, c, m)[0], C)
            p.update(hud_item_id=items.WATER)
            if change == "section":
                s["section_signal"] = 9
            else:
                p["weapon_id_hint"] = "0x0244"
            self.assertEqual(action.decide(17, s, c, m)[0], 0)
            self.assertIsNone(action.selection)

    def test_fire_bow_ninth_section_needs_the_same_airborne_crane_and_bar(self):
        s, c, m, p = room()
        c[36].update(role=14, form=14)
        p.update(character_id=12, weapon_id_hint="0x0246")
        c[29], m[29] = c.pop(28), m.pop(28)
        c[29]["hp"] = 529
        s.update(section_signal=9, timer_hint=76, boss=dict(name="左慈", slot=2, hp_pixels=529))
        self.assertEqual(Reserve().decide(4, s, c, m)[0], D)
        for target, key, value in (
                (s, "section_signal", 10), (s, "timer_hint", 7), (s, "position_suspended", True),
                (s, "hit_lanes", [1]), (s, "edge_attacks", [1]), (s, "players", {1: p, 2: p}),
                (p, "weapon_id_hint", "0x0244"), (p, "gauge_full", 1), (p, "character_id", 3),
                (p, "item_candidates", []), (s["boss"], "slot", 1), (s["boss"], "hp_pixels", 530),
                (s["boss"], "name", "孟优"), (c[29], "form", 45), (c[29], "role", 65),
                (m[29], "vertical_offset", 0), (m[29], "world_x", m[36]["world_x"]+80)):
            with self.subTest(key=key, value=value):
                saved = dict(target)
                target[key] = value
                self.assertIsNone(Reserve().decide(4, s, c, m))
                target.clear()
                target.update(saved)
        p.update(hud_item_id=None)
        check = Reserve()
        self.assertEqual(check.decide(5, s, c, m)[0], C)
        p.update(hud_item_id=items.WATER)
        c[29]["hp"] = 517
        self.assertEqual(check.decide(19, s, c, m)[0], 0)
        self.assertIsNone(check.selection)

    def test_drink_one_from_confirmed_stack_then_wait(self):
        for size in (2, 3, 5):
            s, c, m, p = room()
            p["item_candidates"][0]["count"] = p["hud_item_count"] = size
            reserve = Reserve()
            self.assertEqual(reserve.decide(4, s, c, m)[0], D)
            p["item_candidates"][0]["count"] = p["hud_item_count"] = size - 1
            self.assertIsNone(reserve.decide(5, s, c, m))

    def test_incomplete_old_selection_never_drinks_blindly(self):
        s, c, m, p = room()
        p.update(hud_item_id=None)
        reserve = Reserve()
        self.assertEqual(reserve.decide(3, s, c, m)[0], C)
        del reserve.bottles
        p.update(hud_item_id=items.WATER)
        self.assertEqual(reserve.decide(17, s, c, m)[0], 0)
        self.assertIsNone(reserve.selection)

    def test_abort_when_count_changes_during_selection(self):
        s, c, m, p = room()
        p.update(hud_item_id=None)
        p["item_candidates"][0]["count"] = 2
        reserve = Reserve()
        self.assertEqual(reserve.decide(3, s, c, m)[0], C)
        p.update(hud_item_id=items.WATER)
        p["item_candidates"][0]["count"] = 1
        self.assertEqual(reserve.decide(17, s, c, m)[0], 0)
        self.assertIsNone(reserve.selection)

    def test_other_route_grounded_no_bars_needed_or_unverified_count(self):
        for change in (dict(weapon_id_hint="0x0248"), dict(gauge_full=1),
                       dict(item_candidates=[dict(id=items.WATER, count=2)])):
            s, c, m, p = room()
            p.update(change)
            self.assertIsNone(Reserve().decide(4, s, c, m))
        s, c, m, p = room()
        m[28].update(vertical_offset=0)
        self.assertIsNone(Reserve().decide(4, s, c, m))
        m[28].update(vertical_offset=-85)
        s["boss"] = dict(name="左慈", slot=2)
        self.assertIsNone(Reserve().decide(4, s, c, m))
        s.update(chapter_signal=5, boss=dict(name="左慈", slot=1))
        self.assertIsNone(Reserve().decide(4, s, c, m))

    def test_no_drink_if_a_new_attacker_approaches_during_selection(self):
        s, c, m, p = room()
        p.update(hud_item_id=None)
        action = Reserve()
        self.assertEqual(action.decide(4, s, c, m)[0], C)
        p.update(hud_item_id=items.WATER)
        c[29] = dict(role=65, hp=28)
        m[29] = dict(m[36], world_x=m[36]["world_x"]-40)
        self.assertEqual(action.decide(18, s, c, m)[0], 0)
        self.assertIsNone(action.selection)


class BearWave(unittest.TestCase):
    def setup_wave(self, role=14, hp=4):
        s, c, m, p, e = scene(role, target=67)
        s.update(chapter=6, chapter_signal=6, phase_byte=8, section_signal=8,
                 timer_hint=12, pause_combat=False)
        c[36]["hp"] = hp
        p.update(hp_pixels=hp, hp_width=112, weapon_id_hint="0x0246", panel_closed=True,
                 selected_slot=1, hud_item_id=WEILINGXIAN, hud_item_count=1,
                 inventory_slot_count=1, item_candidates=[dict(id=WEILINGXIAN, slot=1, count=1)])
        action = HerbRecovery()
        self.assertIsNone(action.decide(1, s, c, m))
        c[28]["hp"] = 0
        s["enemies"] = []
        return action, s, c, m, p

    def gate(self):
        _, s, c, m, p = self.setup_wave(5, 14)
        p.update(hp_width=104, weapon_id_hint="0x024C")
        s.update(chapter=5, chapter_signal=7, phase_byte=0, section_signal=2, timer_hint=10,
                 edge_attacks=[], hit_lanes=[], boss=None,
                 sprites=[(417, 135, 32, 28, 7, 0, 0x567F76)])
        return GateRecovery(), s, c, m, p

    def test_recovery_waits_for_the_right_exit_and_uses_one_herb(self):
        gate, s, c, m, p = self.gate()
        self.assertEqual(gate.decide(1, s, c, m)[0], D)
        self.assertIsNone(gate.decide(2, s, c, m))
        for field, value in (("sprites", []), ("section_signal", 1), ("timer_hint", 7),
                             ("boss", {"name": "周泰"}), ("edge_attacks", [{"slot": 1}]),
                             ("transition", True), ("players", {1: p, 2: p})):
            self.assertIsNone(GateRecovery().decide(1, dict(s, **{field: value}), c, m))

    def test_gate_keeps_the_herb_for_critical_hp_and_rechecks_the_wheel(self):
        gate, s, c, m, p = self.gate()
        for hp in (35, 0):
            c[36]["hp"] = hp
            self.assertIsNone(gate.decide(1, s, c, m))
        c[36]["hp"] = 14
        p["hud_item_id"] = None
        self.assertEqual(gate.decide(3, s, c, m)[0], C)
        c[28]["hp"] = 1
        p.update(open_panel="items", panel_closed=False)
        self.assertEqual(gate.decide(4, s, c, m)[0], C)
        c[28]["hp"] = 0
        p.update(open_panel=None, panel_closed=True, hud_item_id=WEILINGXIAN)
        self.assertIsNone(gate.decide(5, s, c, m))
        self.assertIsNone(GateRecovery().decide(5, s, c, m, blocked=True))
        p["item_candidates"][0]["count"] = 2
        self.assertIsNone(GateRecovery().decide(5, s, c, m))

    def sword_exit(self):
        s, c, m, p, enemy = scene(5, target=67)
        s.update(chapter=6, chapter_signal=6, phase_byte=8, section_signal=8,
                 timer_hint=18, pause_combat=False, hit_lanes=[], edge_attacks=[])
        c[36]["hp"] = 44
        p.update(hp_pixels=44, hp_width=112, weapon_id_hint="0x0262", gauge_full=0,
                 panel_closed=True, selected_slot=1, hud_item_id=items.WATER, hud_item_count=1,
                 inventory_slot_count=1, item_candidates=[dict(id=items.WATER, slot=1, count=1)])
        take = HerbRecovery()
        self.assertIsNone(take.decide(1, s, c, m))
        c[28]["hp"] = 0
        s["enemies"] = []
        return take, s, c, m, p

    def test_red_sword_drinks_only_once_between_visible_bear_and_rulers(self):
        take, s, c, m, p = self.sword_exit()
        self.assertIsNone(HerbRecovery().decide(2, s, c, m))
        self.assertEqual(take.decide(2, s, c, m)[0], D)
        self.assertIsNone(take.decide(3, s, c, m))

    def test_red_sword_last_bear_panel_opens_selects_closes_rechecks(self):
        take, s, c, m, p = self.sword_exit()
        p.update(selected_slot=None, hud_item_id=None, hud_item_count=0)
        self.assertEqual(take.decide(2, s, c, m)[0], C)
        p.update(panel_closed=False, open_panel="items", panel_slots=[
            dict(slot=1, id=items.WATER, count=1, direction=7)])
        s.update(pause_combat=True, enemies=[dict(slot=1, shape=0x531303)])
        for f in range(3, 15):
            self.assertEqual(take.decide(f, s, c, m)[0], 0)
        self.assertEqual(take.decide(15, s, c, m)[0], items.VECTOR["7"])
        for f in range(16, 23):
            self.assertEqual(take.decide(f, s, c, m)[0], 0)
        p.update(panel_closed=True, open_panel=None, selected_slot=1,
                 hud_item_id=items.WATER, hud_item_count=1)
        s.update(pause_combat=False, enemies=[])
        self.assertEqual(take.decide(23, s, c, m)[0], D)

    def test_bear_water_tracks_the_same_meter_from_selection_to_use(self):
        take, s, c, m, p = self.sword_exit()
        p.update(gauge_full=1)
        self.assertEqual(take.decide(2, s, c, m)[0], D)
        take, s, c, m, p = self.sword_exit()
        take.last_bear = None
        self.assertIsNone(take.decide(2, s, c, m))
        take, s, c, m, p = self.sword_exit()
        p.update(gauge_full=True)
        self.assertIsNone(take.decide(2, s, c, m))

    def test_bear_water_rejects_another_identity_wrong_weapon_or_meter(self):
        for fields in (dict(gauge_full=2), dict(gauge_full=None), dict(character_id=14),
                       dict(form_hint=31), dict(weapon_id_hint=None), dict(weapon_id_hint="0x024D"),
                       dict(weapon_id_hint="0x024C"), dict(position_valid=False),
                       dict(inventory_slot_count=2), dict(item_candidates=[]),
                       dict(item_candidates=[dict(slot=1, id=items.WATER, count=2)])):
            take, s, c, m, p = self.sword_exit()
            p.update(fields)
            self.assertIsNone(take.decide(2, s, c, m), fields)

    def test_bear_water_rejects_threat_during_selection(self):
        for case in ("wrong_pose", "wrong_slot", "live", "flight", "prompt", "busy",
                     "timer", "revive", "stale", "replace", "lost", "fire", "leader"):
            take, s, c, m, p = self.sword_exit()
            p.update(hud_item_id=None, selected_slot=None)
            self.assertEqual(take.decide(2, s, c, m)[0], C)
            p.update(hud_item_id=items.WATER, selected_slot=1)
            if case == "wrong_pose":
                s["enemies"] = [dict(slot=1, shape=0x531302)]
            elif case == "wrong_slot":
                s["enemies"] = [dict(slot=2, shape=0x531303)]
            elif case == "live":
                c[29] = dict(role=44, hp=704)
            elif case == "flight":
                m[36]["vertical_offset"] = -2
            elif case == "prompt":
                s["prompt"] = 1
            elif case == "timer":
                s["timer_hint"] = 3
            elif case == "revive":
                c[28]["hp"] = 1
            elif case == "replace":
                c[36]["form"] = 16
            elif case == "lost":
                p["gauge_full"] = 1
            elif case == "fire":
                s["hit_lanes"] = [dict(slot=1)]
            elif case == "leader":
                s["second_boss"] = dict(name="曹操")
            for f in range(3, 20):
                if case == "stale" and f == 3:
                    continue
                result = take.decide(f, s, c, m, blocked=(case == "busy"))
                self.assertNotEqual(result and result[0], D, case)

    def test_one_use_only_after_bears_and_before_rulers(self):
        for role in (3, 14):
            action, s, c, m, p = self.setup_wave(role, 32)
            self.assertIsNone(HerbRecovery().decide(2, s, c, m))
            self.assertEqual(action.decide(2, s, c, m)[0], D)
            self.assertIsNone(action.decide(3, s, c, m))

    def test_only_measured_bows_and_critical_health(self):
        for role, hp in ((14, 0), (14, 38), (3, 66), (1, 4), (16, 4)):
            action, s, c, m, p = self.setup_wave(role, hp)
            self.assertIsNone(action.decide(2, s, c, m))
        for unsafe in ("second_player", "gap", "enemy", "offscreen", "rulers", "timer",
                       "partial", "duplicate", "multiple", "guard", "other_room", "no_capacity",
                       "hidden_body", "weapon", "rolling", "edge", "freeze"):
            action, s, c, m, p = self.setup_wave()
            if unsafe == "second_player":
                s["players"][2] = p.copy()
            elif unsafe == "enemy":
                c[28]["hp"] = 1
                s["enemies"] = [dict(slot=1)]
            elif unsafe == "offscreen":
                c[32] = dict(role=48, hp=61)
            elif unsafe == "rulers":
                c[29] = dict(role=9, hp=704)
            elif unsafe == "timer":
                s["timer_hint"] = 4
            elif unsafe == "partial":
                p["inventory_slot_count"] = 2
            elif unsafe == "duplicate":
                p["inventory_slot_count"] = 2
                p["item_candidates"].append(dict(slot=2, id=WEILINGXIAN, count=1))
            elif unsafe == "multiple":
                p["item_candidates"][0]["count"] = 2
            elif unsafe == "other_room":
                s["phase_byte"] = 2
            elif unsafe == "no_capacity":
                p["hp_width"] = None
            elif unsafe == "hidden_body":
                p["position_valid"] = False
            elif unsafe == "weapon":
                p["weapon_id_hint"] = "0x0244"
            elif unsafe == "rolling":
                m[36]["mode"] = 6
            elif unsafe == "edge":
                s["edge_attacks"] = [dict(slot=1)]
            elif unsafe == "freeze":
                s["position_suspended"] = True
            with self.subTest(unsafe=unsafe):
                self.assertIsNone(action.decide(4 if unsafe == "gap" else 2, s, c, m,
                                                blocked=unsafe == "guard"))

    def test_wheel_checks_again_after_a_defeated_body_flickers(self):
        for interrupted in ("nothing", "hit", "guard", "rulers", "weapon", "quantity", "gap"):
            action, s, c, m, p = self.setup_wave()
            p["hud_item_id"] = "0x021E"
            self.assertEqual(action.decide(2, s, c, m)[0], C)
            # An animation can still be visible after its combat HP reached zero.
            s["enemies"] = [dict(slot=1)]
            for f in range(3, 15):
                self.assertEqual(action.decide(f, s, c, m)[0], 0)
            p["hud_item_id"] = WEILINGXIAN
            if interrupted == "hit":
                m[36]["mode"] = 8
            elif interrupted == "rulers":
                c[29] = dict(role=22, hp=704)
            elif interrupted == "weapon":
                p["weapon_id_hint"] = None
            elif interrupted == "quantity":
                p["item_candidates"] = []
            move = action.decide(16 if interrupted == "gap" else 15, s, c, m,
                                 blocked=interrupted == "guard")
            self.assertEqual(bool(move and move[0] == D), interrupted == "nothing")
            self.assertIsNone(action.selection)

    def test_only_the_defeated_bears_own_flashing_pose_can_be_ignored(self):
        for case in ("flashing", "revived", "other_slot", "new_pose", "unknown", "two_edges",
                     "reused", "absent", "bad_form", "missing_hp"):
            action, s, c, m, p = self.setup_wave(hp=32)
            p["hud_item_id"] = "0x021E"
            self.assertEqual(action.decide(2, s, c, m)[0], C)
            for f in range(3, 15):
                action.decide(f, s, c, m)
            p["hud_item_id"] = WEILINGXIAN
            edge = dict(slot=1, shape=0x531303)
            s["edge_attacks"] = [edge]
            if case == "revived":
                c[28]["hp"] = 1
            elif case == "other_slot":
                edge["slot"] = 2
            elif case == "new_pose":
                edge["shape"] = 0x530DF9
            elif case == "unknown":
                edge.pop("slot")
            elif case == "two_edges":
                s["edge_attacks"].append(dict(slot=2, shape=0x531303))
            elif case == "reused":
                c[28] = dict(role=48, form=48, hp=0)
            elif case == "absent":
                c.pop(28)
            elif case == "bad_form":
                c[28]["form"] = 44
            elif case == "missing_hp":
                c[28].pop("hp")
            with self.subTest(case=case):
                move = action.decide(15, s, c, m)
                self.assertEqual(bool(move and move[0] == D), case == "flashing")
                self.assertIsNone(action.selection)


if __name__ == "__main__":
    unittest.main()
