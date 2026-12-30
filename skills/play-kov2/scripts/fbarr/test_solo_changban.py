"""Solo Changban routing and ordinary 1P Zhao Yun weapon observations."""
import struct
import unittest

if __package__:
    from . import kov2_state, solo_changban as route
    from .pgm import A, B, C, D, LEFT, RIGHT, UP
    from .test_live_chain import scene
else:
    import kov2_state
    import solo_changban as route
    from pgm import A, B, C, D, LEFT, RIGHT, UP
    from test_live_chain import scene


def road(role=2, phase=0, section=1):
    s, c, m, p, e = scene(role, target=58)
    s.update(chapter=3, chapter_signal=3, phase_byte=phase, section_signal=section,
             enemies=[], pause_combat=False)
    s["camera"]["x"] = 1040
    p.update(inventory_slot_count=0, panel_closed=True, score=200)
    if role in (2, 13):
        p["weapon_id_hint"] = route.PLAIN
    m[36].update(world_x=1210, world_y=180)
    return s, c, m, p, e


class OrdinarySpear(unittest.TestCase):
    def test_portrait_seat_tag_inventory_and_halberd_boundary(self):
        r = bytearray(0x20000)
        struct.pack_into(">IIHH", r, 0xDB86, 0x386A80, 0xA00000, 2, 0x200)
        r[0x13AD1] = 3

        def check(*codes, hero=2, seat=0):
            rows = [dict(id=code, count=1) for code in codes]
            return kov2_state._weapon_id_hint(r, seat, hero, rows, {}, [])

        self.assertEqual(check(), route.PLAIN)
        self.assertIsNone(check(hero=11))
        self.assertIsNone(check(seat=1))
        r[0x11534] = 1
        self.assertIsNone(check())
        self.assertEqual(check(route.SPEAR), route.PLAIN)
        self.assertIsNone(check("0x025C"))
        self.assertIsNone(check("0x023F"))
        r[0x13DC9] = 6
        self.assertIsNone(check(route.SPEAR))
        struct.pack_into(">I", r, 0xDB86, 0x386AC0)
        self.assertIsNone(check(route.SPEAR))
        self.assertEqual(check(route.PLAIN), route.SPEAR)
        r[0x11534] = 0
        self.assertEqual(check(), route.SPEAR)
        r[0xDB91] = 1
        self.assertIsNone(check())


class Crossing(unittest.TestCase):
    @staticmethod
    def _rim():
        s, c, m, p, e = road(19, 1, 2)
        s["camera"].update(x=1457, y=12)
        s["well"] = dict(rim=dict(position_valid=False, world_x=1962, world_y=180))
        s["sprites"].append((345, 135, 80, 28, 7, 0, 0x5682B5))
        m[36].update(world_x=1871, world_y=198)
        return route.Changban(), s, c, m, e

    def test_approaching_well_needs_a_sustained_stall_and_then_stops_in_bounds(self):
        ai, s, c, m, _ = self._rim()
        for f in range(80):
            self.assertIsNone(ai.decide(f, s, c, m))
        self.assertEqual(ai.decide(80, s, c, m)[0], LEFT | UP)
        m[36].update(world_x=1815, world_y=177)
        self.assertEqual(ai.decide(81, s, c, m)[0], LEFT | UP)
        m[36].update(world_x=1788, world_y=170)
        self.assertIsNone(ai.decide(82, s, c, m))

    def test_approach_to_the_well_never_takes_over_a_live_event(self):
        for event in ("left", "enemy", "rim", "child", "attack", "food", "guard", "movement"):
            with self.subTest(event=event):
                ai, s, c, m, e = self._rim()
                for f in range(80):
                    self.assertIsNone(ai.decide(f, s, c, m))
                if event == "left":
                    s["sprites"].append((25, 135, 80, 28, 7, 1, 0x5682B5))
                elif event == "enemy":
                    s["enemies"] = [e]
                elif event == "rim":
                    s["well"]["rim"]["position_valid"] = True
                elif event == "child":
                    s["well"]["adou"] = dict(position_valid=True)
                elif event == "attack":
                    s["edge_attacks"] = [dict(slot=1)]
                elif event == "food":
                    s["drops"] = [dict(observed_heal_pixels=7)]
                elif event == "movement":
                    s["camera"]["x"] += 1
                self.assertIsNone(ai.decide(80, s, c, m, guarded=event == "guard"))

    def test_stuck_retreat_and_observation_gaps_restart_the_wait(self):
        ai, s, c, m, _ = self._rim()
        for f in range(176):
            result = ai.decide(f, s, c, m)
            self.assertEqual(bool(result), f >= 80)
        self.assertIsNone(ai.decide(176, s, c, m))
        self.assertIsNone(ai.decide(1000, s, c, m))

    def test_equipped_pang_tong_prefers_missing_well_water_to_a_second_knife(self):
        for role in (8, 19):
            s, c, m, p, _ = road(role)
            p.update(lives_with_current=2, weapon_id_hint="0x0253", item_candidates=[])
            self.assertEqual(route._choice(p, 88)[0], A)
            p.update(item_candidates=[dict(id="0x021B", count=1, slot=1)], inventory_slot_count=1)
            self.assertEqual(route._choice(p, 88)[0], B)
            p.update(weapon_id_hint="0x0251", item_candidates=[], inventory_slot_count=0)
            self.assertEqual(route._choice(p, 88)[0], B)

    def test_expert_pang_tong_with_wudao_and_water_avoids_jiangxia_carts(self):
        for role, mode, weapon, expected in (
                (8, "R", "0x0253", A), (8, "N", "0x0253", B),
                (19, "R", "0x0253", A), (19, "N", "0x0253", B),
                (19, "R", "0x0251", B), (8, "R", "0x0251", B)):
            s, c, m, p, _ = road(role)
            p.update(lives_with_current=2, weapon_id_hint=weapon,
                     item_candidates=[dict(id="0x021B", count=1, slot=1)],
                     inventory_slot_count=1)
            self.assertEqual(route._choice(p, 88, mode)[0], expected)

    def test_jiangxia_cart_driver_align_then_attack_without_forward(self):
        s, c, m, p, e = road(8, 2, 2)
        s["camera"].update(x=1085, y=27)
        m[36].update(world_x=1501, world_y=206)
        s["sprites"].extend([(297, 107, 144, 42, 6, 1, 0x7842D4),
                             (398, 76, 80, 73, 25, 1, 0x4CBCDB),
                             (297, 167, 144, 42, 6, 1, 0x7848D5),
                             (403, 136, 80, 74, 25, 1, 0x4CD48D)])
        ai = route.Changban()
        self.assertEqual(ai.decide(1, s, c, m)[0], UP)
        m[36]["world_y"] = 227
        self.assertEqual(ai.decide(2, s, c, m)[0], route.DOWN)
        m[36]["world_y"] = 233
        s["sprites"][0][5] = 1
        self.assertEqual(ai.decide(3, s, c, m)[0], RIGHT)
        s["sprites"][0][5] = 0
        self.assertEqual(ai.decide(4, s, c, m)[0], 0)
        self.assertEqual(ai.decide(8, s, c, m)[0], A)
        self.assertIsNone(ai.decide(9, s, c, m, guarded=True))
        s["enemies"] = [e]
        self.assertIsNone(ai.decide(10, s, c, m))

    def test_jiangxia_driver_requires_pair_near_player_and_no_exit(self):
        s, c, m, p, e = road(19, 2, 2)
        s["camera"].update(x=1085, y=27)
        m[36].update(world_x=1501, world_y=235)
        ai = route.Changban()
        s["sprites"].append((297, 167, 144, 42, 6, 1, 0x7842D4))
        self.assertIsNone(ai.decide(1, s, c, m))
        s["sprites"].append((398, 76, 80, 73, 25, 1, 0x4CBCDB))
        self.assertIsNone(ai.decide(2, s, c, m))
        s["sprites"][-1] = (398, 135, 80, 74, 25, 1, 0x4CBE4C)
        self.assertEqual(ai.decide(3, s, c, m)[0], A)
        s["exit_hint"] = True
        self.assertIsNone(ai.decide(4, s, c, m))
        s.update(exit_hint=False, section_signal=1)
        self.assertIsNone(ai.decide(5, s, c, m))
        s["section_signal"] = 2
        m[36]["world_x"] = 1387
        self.assertIsNone(ai.decide(6, s, c, m))

    def test_jiangxia_passage_uses_live_upper_props_and_yields_to_fights(self):
        s, c, m, p, e = road(8, 2, 1)
        p["lives_with_current"] = 2
        s["camera"].update(x=639, y=16)
        m[36].update(world_x=1053, world_y=203)
        ai = route.Changban()
        s["sprites"] += [(415, 109, 112, 137, 8, 0, 0x78D2BD)]
        self.assertIsNone(ai.decide(1, s, c, m))
        s["sprites"].append((405, 50, 112, 137, 8, 0, 0x78D2BD))
        self.assertEqual(ai.decide(6, s, c, m)[0], RIGHT | A)
        self.assertEqual(ai.decide(9, s, c, m)[0], RIGHT)
        self.assertIsNone(ai.decide(10, s, c, m, guarded=True))
        s["enemies"] = [e]
        self.assertIsNone(ai.decide(11, s, c, m))
        s["enemies"] = []
        s["section_signal"] = 2
        m[36]["world_y"] = 179
        self.assertEqual(ai.decide(12, s, c, m)[0], route.DOWN)
        s["sprites"][-1] = (397, 88, 128, 86, 8, 0, 0x78BF9C)
        self.assertEqual(ai.decide(13, s, c, m)[0], RIGHT | A)
        s["sprites"][-1] = (375, 98, 144, 72, 8, 1, 0x77BE8C)
        self.assertEqual(ai.decide(14, s, c, m)[0], RIGHT | A)
        s["drops"] = [dict(item_id=route.items.HERB)]
        self.assertIsNone(ai.decide(15, s, c, m))
        s.update(phase_byte=1, drops=[])
        self.assertIsNone(ai.decide(16, s, c, m))

    def test_kicked_spear_box_follows_only_its_solo_origin_and_depth(self):
        def read(x, pos=0x17C62, depth=220, other=False, palette=8):
            ram = bytearray(0x20000)
            ram[0x13DDA] = 1
            ram[0x13DDA+0x406] = int(other)
            token = bytes(range(10))
            ram[pos:pos+10] = token
            rows = [[x-410-24, 176, 48, 25, palette, 0, 0x779F93]]
            return kov2_state._chests(bytes(ram), rows, {pos: depth}, {token: 0}, 410, 27, (3, 6))

        for x in (728, 774, 800):
            box, = read(x)
            self.assertEqual((box["source"], box["world_x"], box["lane_y"]), ("refuge_spear", x, 193))
        self.assertFalse(read(801))
        self.assertFalse(read(800, pos=0x17C6C))
        self.assertFalse(read(800, depth=219))
        self.assertFalse(read(800, other=True))
        self.assertFalse(read(800, palette=7))
        for x in (704, 720):
            self.assertNotIn("source", read(x, other=True)[0])

    def test_chase_a_kicked_box_without_inventing_a_spear_drop(self):
        for role in (2, 13):
            s, c, m, p, _ = road(role, phase=6)
            ctl = route.Changban()
            m[36].update(world_x=654, world_y=220)
            s["chests"] = [dict(style="wood", world_x=800, world_y=220)]
            self.assertEqual(ctl.decide(1, s, c, m)[0], 0)
            s["chests"][0]["source"] = "refuge_spear"
            self.assertEqual(ctl.decide(2, s, c, m)[0], RIGHT)
            self.assertIsNone(ctl.received)
            s["chests"] = []
            for tick in range(3, 51):
                self.assertEqual(ctl.decide(tick, s, c, m)[0], 0)
            self.assertEqual(ctl.decide(51, s, c, m)[0], LEFT)

    def test_finish_the_last_strike_before_opening_the_spear_menu(self):
        for role in (2, 13):
            s, c, m, p, _ = road(role, phase=6)
            ctl = route.Changban()
            p.update(item_candidates=[dict(id=route.SPEAR, slot=1, count=1)],
                     inventory_slot_count=1, weapon_id_hint=route.PLAIN)
            m[36].update(mode=3)
            self.assertEqual(ctl.decide(1, s, c, m)[0], 0)
            self.assertIsNone(ctl.equip)
            m[36].update(mode=2)
            self.assertEqual(ctl.decide(2, s, c, m)[0], 0)
            self.assertIsNotNone(ctl.equip)
            m[36].update(mode=3)
            ctl = route.Changban()
            for tick in range(54):
                self.assertEqual(ctl.decide(tick, s, c, m)[0], 0)
            self.assertEqual(ctl.decide(54, s, c, m)[0], LEFT)
            self.assertIsNone(ctl.equip)

    def test_spear_recheck_after_an_enemy_returns_before_the_use_button(self):
        s, c, m, p, e = road(13, phase=6)
        p.update(item_candidates=[dict(id=route.SPEAR, slot=1, count=1)], inventory_slot_count=1)
        ai = route.Changban()
        tick = lambda f: ai.decide(f, s, c, m, protect_spear=True)
        self.assertEqual(tick(0)[0], 0)
        s["enemies"] = [e]
        self.assertIsNone(tick(1))
        self.assertIsNone(ai.equip)
        self.assertIsNone(ai.leave)
        s["enemies"] = []
        for f in range(2, 7):
            self.assertEqual(tick(f)[0], 0)
        # A second flicker resets the waiting period.
        s["enemies"] = [e]
        self.assertIsNone(tick(7))
        s["enemies"] = []
        for f in range(8, 16):
            self.assertEqual(tick(f)[0], 0)
            self.assertIsNone(ai.equip)
        self.assertEqual(tick(16)[0], 0)
        self.assertIsNotNone(ai.equip)
        s["enemies"] = [e]
        self.assertIsNone(tick(17))
        self.assertEqual(ai.leave, 17)
        s["enemies"] = []
        self.assertEqual(tick(18)[0], LEFT)

    def test_spear_recheck_never_repeats_use_or_switches_unrelated_routes(self):
        for reason in ("default", "other", "expert", "used", "open", "hand", "bag", "left"):
            s, c, m, p, e = road(2 if reason == "other" else 13, phase=6)
            p.update(item_candidates=[dict(id=route.SPEAR, slot=1, count=1)], inventory_slot_count=1)
            ai = route.Changban()
            def tick(f):
                return ai.decide(f, s, c, m, mode="R" if reason == "expert" else "N",
                                 protect_spear=reason != "default")
            self.assertEqual(tick(0)[0], 0)
            s["enemies"] = [e]
            if reason == "used":
                ai.equip.used = 0
            if reason == "open":
                p.update(open_panel="items", panel_closed=False)
            if reason == "hand":
                p.update(weapon_id_hint=None)
            if reason == "bag":
                p.update(item_candidates=[], inventory_slot_count=0)
            if reason == "left":
                s["phase_byte"] = 0
            self.assertIsNone(tick(1), reason)
            self.assertIsNone(ai.equip, reason)
            self.assertEqual(ai.leave, 1, reason)

    def test_restart_only_after_an_identified_item_panel_has_closed_and_the_pack_is_gone(self):
        s, c, m, p, e = road(13, phase=6)
        p.update(item_candidates=[dict(id=route.SPEAR, slot=1, count=1)], inventory_slot_count=1)
        ai = route.Changban()
        def tick(f):
            return ai.decide(f, s, c, m, protect_spear=True)
        self.assertEqual(tick(0)[0], 0)
        s["enemies"] = [e]
        p.update(open_panel="items", panel_closed=False, panel_slots=[dict(id=route.SPEAR)])
        self.assertIsNone(tick(1))
        self.assertIsNone(ai.equip)
        self.assertIsNone(ai.leave)
        s["enemies"] = []
        self.assertIsNone(tick(2))
        p.update(open_panel=None, panel_closed=True)
        for f in range(3, 11):
            self.assertEqual(tick(f)[0], 0)
            self.assertIsNone(ai.equip)
        self.assertEqual(tick(11)[0], 0)
        self.assertIsNotNone(ai.equip)

    def test_blood_zhao_uses_one_crowd_attack_before_the_spear_chest(self):
        s, c, m, p, e = road(13, phase=6)
        m[36].update(world_x=434, world_y=212)
        s["chests"] = [dict(style="wood", world_x=704, world_y=220, position_valid=True)]
        s["sprites"][0][5] = 0
        p["gauge_full"] = 2
        for i, x, y in ((28, 560, 220), (29, 484, 185), (30, 598, 180)):
            c[i] = dict(role=56, hp=80)
            m[i] = dict(m[36], world_x=x, world_y=y, mode=2)
        s["enemies"] = [dict(e, slot=i) for i in (1, 2, 3)]
        for why in ("good", "disabled", "blocked", "reserve", "alone", "facing", "expert", "healthy", "early", "ground"):
            ai = route.Changban()
            p["lives_with_current"] = 2 if why == "early" else 1
            c[36]["hp"] = 41 if why == "healthy" else 32
            p["gauge_full"] = 1 if why == "reserve" else 2
            s["sprites"][0][5] = int(why == "facing")
            s["enemies"] = [dict(e, slot=i) for i in ((1,) if why == "alone" else (1, 2, 3))]
            if why == "ground":
                s["drops"] = [dict(item_id=route.SPEAR, center_x=180, lane_y=160)]
            def tick(f):
                return ai.decide(f, s, c, m, mode="R" if why == "expert" else "N",
                                 guarded=why == "blocked", protect_spear=why != "disabled")
            moves = [tick(i) for i in range(20)]
            if why == "good":
                self.assertEqual([z[0] for z in moves[:9]], [route.motion_key("236B", RIGHT, n) for n in range(9)])
                self.assertFalse(any(z[0] & B for z in moves[9:]))
            else:
                self.assertFalse(any(z and (z[0] & B) for z in moves), why)

    def test_final_bar_requires_imminent_theft_and_no_gold_bead(self):
        for why in ("threat", "gold", "unknown", "incomplete", "one_missing", "duplicates",
                    "no_attack", "other_lane", "no_bar", "interrupted", "guard", "advice",
                    "turned", "unknown_direction", "turned_before_commit",
                    "critical", "reserve", "wrong_slot", "gold_ready"):
            with self.subTest(why=why):
                s, c, m, p, e = road(13, phase=6)
                ai = route.Changban()
                c[36]["hp"] = 32
                p.update(lives_with_current=1, gauge_full=1, item_candidates=[dict(id="0x022D", count=1)],
                         inventory_slot_count=1)
                m[36].update(world_x=460, world_y=216)
                s["chests"] = [dict(style="wood", world_x=704, world_y=220, position_valid=True)]
                for i, x, y in ((28, 635, 220), (29, 490, 198), (30, 591, 180)):
                    c[i] = dict(role=56, hp=80)
                    m[i] = dict(m[36], world_x=x, world_y=y, mode=3 if i == 28 else 2)
                s["enemies"] = [dict(e, slot=i) for i in (1, 2, 3)]
                if why == "gold":
                    p["item_candidates"][0]["id"] = "0x022A"
                if why == "unknown":
                    del p["inventory_slot_count"]
                if why == "incomplete":
                    p["inventory_slot_count"] += 1
                if why == "one_missing":
                    s["enemies"].pop()
                if why == "duplicates":
                    s["enemies"][-1]["slot"] = 2
                if why == "no_attack":
                    m[28]["mode"] = 2
                if why == "other_lane":
                    m[28]["world_y"] += 30
                if why == "no_bar":
                    p["gauge_full"] = 0
                if why == "turned":
                    s["sprites"][1][5] = 0
                if why == "unknown_direction":
                    s["enemies"][0].pop("sprite_index")
                if why in ("critical", "reserve", "wrong_slot", "gold_ready"):
                    c[36]["hp"] = 15 if why == "reserve" else 12
                    p.update(inventory_slot_count=2, selected_slot=1, hud_item_id="0x021B", hud_item_count=1,
                             item_candidates=[dict(slot=1, id="0x021B", count=1),
                                              dict(slot=2, id="0x022A", count=1)])
                    if why == "wrong_slot":
                        p["selected_slot"] = 2
                    if why == "gold_ready":
                        p.update(selected_slot=2, hud_item_id="0x022A")
                moves = []
                for f in range(13):
                    if why == "interrupted" and f == 6:
                        m[28]["mode"] = 8
                    if why == "turned_before_commit" and f == 6:
                        s["sprites"][1][5] = 0
                    move = ai.decide(f, s, c, m, protect_spear=why != "advice", guarded=why == "guard")
                    moves.append(move[0] if move else 0)
                if why in ("threat", "critical"):
                    self.assertEqual(moves[:9], [route.motion_key("236B", RIGHT, i) for i in range(9)])
                    self.assertFalse(any(key & B for key in moves[9:]))
                else:
                    self.assertFalse(any(key & B for key in moves))

    def test_spear_still_selected_after_combat_is_checked_again_before_use(self):
        for change in ("none", "different", "bag", "enemy", "unverified"):
            s, c, m, p, e = road(13, phase=6)
            p.update(item_candidates=[dict(id=route.SPEAR, slot=1, count=1)], inventory_slot_count=1,
                     selected_slot=1, hud_item_id=route.SPEAR, hud_item_count=1)
            ai = route.Changban()
            keys = []
            for frame in range(80):
                s["enemies"] = [e] if frame == 1 or frame == 16 and change == "enemy" else []
                if frame == 16:
                    if change == "different":
                        p["hud_item_id"] = route.PLAIN
                    elif change == "bag":
                        p["item_candidates"] = []
                if frame == 25 and change == "none":
                    p.update(item_candidates=[dict(id=route.PLAIN, slot=1, count=1)],
                             weapon_id_hint=route.SPEAR, hud_item_id=route.PLAIN)
                if frame == 61 and change == "none":
                    p.update(item_candidates=[], inventory_slot_count=0, selected_slot=None,
                             hud_item_id=None, hud_item_count=None)
                move = ai.decide(frame, s, c, m, protect_spear=True)
                keys.append(move[0] if move else 0)
            self.assertNotIn(C, keys)
            self.assertEqual(keys.count(D), int(change in ("none", "unverified")), change)
            self.assertEqual(keys.count(B | C), int(change == "none"), change)

    def test_route_vote_only_during_this_fork(self):
        for role in route.reactions.PLAYER_ROLES:
            s, c, m, p, e = road(role)
            ai = route.Changban()
            s.update(prompt="choice", choice_marks=dict(A=0, B=0), pause_combat=True)
            vote = ai.decide(14, s, c, m)[0]
            self.assertIn(vote, (A, B))
            s["choice_marks"]["B" if vote == B else "A"] = 1
            self.assertEqual(ai.decide(15, s, c, m)[0], 0)
            s["chapter"] = 4
            self.assertIsNone(ai.decide(16, s, c, m))
            s.update(chapter=3, prompt="dialogue")
            self.assertIsNone(ai.decide(17, s, c, m))

    def test_no_automatic_escort_skill_or_shot_through_civilian(self):
        s, c, m, p, e = road(13, section=0)
        ai = route.Changban()
        s["enemies"] = [e]
        s["sprites"].append([156, 96, 64, 64, 6, 1, 0x555BD7])
        self.assertFalse(ai.decide(9, s, c, m)[0] & (A | B | D))
        s["sprites"][-1][0] = 20
        self.assertEqual(ai.decide(10, s, c, m)[0], A)
        s["players"][2] = dict(p)
        self.assertIsNone(ai.decide(11, s, c, m))

    def test_spear_room_requires_space_and_world_position(self):
        for role in (2, 13):
            s, c, m, p, e = road(role)
            ai = route.Changban()
            self.assertEqual(ai.decide(1, s, c, m)[0], LEFT | UP)
            s["camera"]["x"] = 1016
            m[36]["world_x"] = 1184
            self.assertEqual(ai.decide(2, s, c, m)[0], UP)
            p["inventory_slot_count"] = 8
            self.assertIsNone(ai.decide(3, s, c, m))
            p["inventory_slot_count"] = 0
            c[36]["hp"], p["lives_with_current"] = 14, 1
            self.assertIsNone(ai.decide(4, s, c, m))
            c[36]["hp"] = 0
            self.assertIsNone(ai.decide(5, s, c, m))
        self.assertIsNone(route.Changban().decide(1, *road(9)[:3]))

    def test_last_life_entry_requires_verified_meter_and_selection(self):
        for case in ("ready", "low", "other_hero", "default", "expert", "empty", "unknown",
                     "mismatch", "gold", "menu", "changed_weapon"):
            with self.subTest(case=case):
                s, c, m, p, e = road(2 if case == "other_hero" else 13)
                c[36]["hp"] = 8 if case == "low" else 13
                p.update(lives_with_current=1, gauge_full=1, inventory_slot_count=2, selected_slot=1,
                         hud_item_id="0x021B", hud_item_count=1,
                         item_candidates=[dict(slot=1, id="0x021B", count=1),
                                          dict(slot=2, id="0x022A", count=1)])
                if case == "empty":
                    p["gauge_full"] = 0
                if case == "unknown":
                    del p["hud_item_id"]
                if case == "mismatch":
                    p["selected_slot"] = 2
                if case == "gold":
                    p.update(selected_slot=2, hud_item_id="0x022A")
                if case == "menu":
                    p["panel_closed"] = False
                if case == "changed_weapon":
                    p["weapon_id_hint"] = "0x025C"
                move = route.Changban().decide(1, s, c, m, mode="R" if case == "expert" else "N",
                                                protect_spear=case != "default")
                if case == "ready":
                    self.assertEqual(move[0], LEFT | UP)
                else:
                    self.assertIsNone(move)

    def test_spear_room_before_section_flip_does_not_reenter_after_camera_gap(self):
        s, c, m, p, e = road(2, section=0)
        ai = route.Changban()
        self.assertEqual(ai.decide(10, s, c, m)[0], LEFT | UP)
        s.update(phase_byte=6, chests=[dict(style="wood", world_x=704, world_y=220, position_valid=False)])
        m[36].update(world_x=341, world_y=190)
        self.assertTrue(ai.decide(11, s, c, m)[0] & RIGHT)
        s.update(phase_byte=0, section_signal=1)
        m[36].update(world_x=1200, world_y=151)
        self.assertIsNone(ai.decide(70, s, c, m))
        self.assertEqual(ai.decide(5, s, c, m)[0], LEFT)

    def test_one_gold_throw_requires_an_actual_selected_stack(self):
        for role in (2, 13):
            s, c, m, p, e = road(role, phase=6)
            ai = route.Changban()
            s.update(chests=[dict(style="wood", world_x=704, world_y=220, position_valid=False)],
                     enemies=[e])
            c[28].update(role=56, form=56)
            m[36].update(world_x=425, world_y=210)
            p.update(item_candidates=[dict(id="0x022A", slot=1, count=7)],
                     inventory_slot_count=1, selected_slot=1, hud_item_id="0x022A", hud_item_count=8)
            self.assertFalse(ai.decide(10, s, c, m)[0] & D)
            p["hud_item_count"] = 7
            self.assertEqual(ai.decide(11, s, c, m)[0], D)
            self.assertFalse(ai.decide(12, s, c, m)[0] & D)

    def test_solo_spear_equipment_requires_receipt_before_discard(self):
        for role, verified in ((2, True), (13, True), (2, False)):
            s, c, m, p, e = road(role, phase=6)
            ai = route.Changban()
            p.update(item_candidates=[dict(id=route.SPEAR, slot=1, count=1)],
                     inventory_slot_count=1, selected_slot=1, hud_item_id=route.SPEAR, hud_item_count=1)
            actions = []
            for n in range(142):
                opened = 30 <= n < 67
                p.update(panel_closed=not opened, open_panel="items" if opened else None,
                         panel_slots=[dict(id=route.SPEAR, count=1, selected=True, direction=5)] if opened else [])
                s["pause_combat"] = opened
                if n == 94 and verified:
                    p.update(item_candidates=[dict(id=route.PLAIN, slot=1, count=1)],
                             weapon_id_hint=route.SPEAR, hud_item_id=route.PLAIN)
                if n == 128 and verified:
                    p.update(item_candidates=[], inventory_slot_count=0, selected_slot=None,
                             hud_item_id=None, hud_item_count=None)
                actions.append(ai.decide(n, s, c, m)[0])
            self.assertEqual(actions.count(D), 1)
            self.assertEqual(actions.count(B | C), int(verified))
            self.assertIsNone(ai.equip)

    def test_no_box_shot_on_the_run_or_repeat_visit(self):
        s, c, m, p, e = road(2, phase=6)
        ai = route.Changban()
        s["chests"] = [dict(style="wood", world_x=704, world_y=220, position_valid=True)]
        m[36].update(world_x=430, world_y=212)
        self.assertTrue(ai.decide(1, s, c, m)[0] & RIGHT)
        self.assertFalse(ai.decide(2, s, c, m)[0] & A)
        m[36].update(world_x=652, world_y=220)
        self.assertEqual(ai.decide(9, s, c, m)[0], A)
        s["drops"] = [dict(item_id=route.SPEAR, center_x=180, lane_y=160)]
        self.assertFalse(ai.decide(10, s, c, m)[0] & D)
        s["phase_byte"] = 0
        self.assertIsNone(ai.decide(11, s, c, m))

    def test_unconfirmed_hand_never_triggers_an_equipment_action(self):
        s, c, m, p, e = road(2, phase=6)
        ai = route.Changban()
        p.update(item_candidates=[dict(id=route.SPEAR, slot=1, count=1)],
                 inventory_slot_count=1, weapon_id_hint=None)
        self.assertEqual(ai.decide(20, s, c, m)[0], LEFT)
        self.assertIsNone(ai.equip)
        p["weapon_id_hint"] = route.PLAIN
        ai = route.Changban()
        keys = [ai.decide(f, s, c, m)[0] for f in range(100)]
        self.assertIn(C, keys)
        self.assertNotIn(B | C, keys)
        self.assertNotIn(D, keys)

    def test_adou_notice_and_score_are_both_required(self):
        s, c, m, p, e = road(9, phase=1, section=4)
        ai = route.Changban()
        s["well"] = dict(adou=dict(position_valid=True, world_x=1812, world_y=185),
                         rim=dict(position_valid=True, world_x=1962, world_y=180))
        m[36].update(world_x=1870, world_y=185)
        self.assertEqual(ai.decide(19, s, c, m)[0], LEFT)
        m[36]["world_x"] = 1815
        self.assertEqual(ai.decide(20, s, c, m)[0], A)
        s["well"]["adou_notice"] = {"sprite_index": 1}
        ai.decide(21, s, c, m)
        self.assertIsNone(ai.saved)
        p["score"] += 600000
        self.assertEqual(ai.decide(22, s, c, m)[0], LEFT)
        self.assertEqual(ai.saved, 22)
        s.update(well={}, section_signal=3)
        self.assertEqual(ai.decide(23, s, c, m)[0], LEFT)
        s["enemies"] = [e]
        self.assertIsNone(ai.decide(24, s, c, m))
        s["enemies"] = []
        self.assertIsNone(ai.decide(6000, s, c, m))

    def test_short_clock_left_arrow_survives_blinks_on_the_way_back(self):
        q, s, c, m = self.early_return()
        s.update(section_signal=5, timer_hint=8)
        c[31]["role"], c[32]["role"], m[31]["mode"] = 58, 59, 2
        q.hero, q.previous, q.returning = 17, 0, True
        self.assertIsNone(q.decide(1, s, c, m))
        s["sprites"].append(next(iter(route.GO_LEFT)))
        self.assertEqual(q.decide(2, s, c, m)[0], LEFT)
        s["sprites"].pop()
        for f in range(3, 57):
            self.assertEqual(q.decide(f, s, c, m)[0], LEFT)
        self.assertIsNone(q.decide(57, s, c, m))

    def test_return_notice_does_not_hide_fighting_or_allow_an_unseen_arrow(self):
        for reason in ("guard", "count", "clock", "move", "edge", "pause", "pose", "hp", "other"):
            with self.subTest(reason=reason):
                q, s, c, m = self.early_return()
                s.update(section_signal=5, timer_hint=9)
                c[31]["role"], c[32]["role"], m[31]["mode"] = 58, 59, 2
                q.hero, q.previous, q.returning = 17, 0, True
                s["sprites"].append(next(iter(route.GO_LEFT)))
                self.assertEqual(q.decide(1, s, c, m)[0], LEFT)
                s["sprites"].pop()
                if reason == "clock":
                    s["timer_hint"] = 98
                if reason == "count":
                    c[28] = dict(role=32, hp=704)
                if reason == "move":
                    m[31]["world_y"] += 1
                if reason == "other":
                    c[32]["role"] = 60
                if reason == "edge":
                    s["edge_attacks"] = [dict(slot=5)]
                if reason == "pause":
                    s["pause_combat"] = True
                if reason == "hp":
                    c[31]["hp"] -= 1
                if reason == "pose":
                    m[31]["mode"] = 3
                self.assertIsNone(q.decide(2, s, c, m, guarded=reason == "guard"))
                self.assertIsNone(q.decide(3, s, c, m))

    @staticmethod
    def early_return():
        s, c, m, p, e = road(20, phase=1, section=4)
        s.update(camera=dict(x=1215, y=19), timer_hint=48)
        m[36].update(world_x=1247, world_y=187)
        c, m = {36: c[36]}, {36: m[36]}
        for i, x, hp, mode in ((31, 1871, 5, 8), (32, 1718, 61, 2)):
            c[i] = dict(role=56, hp=hp)
            m[i] = dict(world_x=x, world_y=192, mode=mode, vertical_offset=0, attack_group=0)
        return route.Changban(), s, c, m

    def test_locked_left_edge_before_rescue_rechecks_the_well(self):
        q, s, c, m = self.early_return()
        for f in range(37):
            self.assertEqual(q.decide(f, s, c, m)[0], LEFT)
        self.assertEqual(q.decide(37, s, c, m)[0], RIGHT)
        m[36]["world_x"] += 3
        self.assertEqual(q.decide(38, s, c, m)[0], RIGHT)
        m[36]["world_x"] = 1742
        s["camera"]["x"] = 1455
        s["well"] = dict(rim=dict(world_x=1962, position_valid=False))
        self.assertEqual(q.decide(39, s, c, m)[0], RIGHT)
        s["prompt"] = "dialogue"
        self.assertIsNone(q.decide(40, s, c, m))
        s["prompt"] = None
        self.assertEqual(q.decide(41, s, c, m)[0], LEFT)

    def test_turn_at_the_bridge_needs_unbroken_observations_and_two_inactive_bodies(self):
        for cause in ("alert", "lane", "soldier", "move", "visible", "one", "fight",
                      "late", "returned", "notice", "arrow", "gap", "saved", "approach", "post"):
            with self.subTest(cause=cause):
                q, s, c, m = self.early_return()
                for f in range(37):
                    q.decide(f, s, c, m)
                if cause == "alert":
                    s["edge_attacks"] = [dict(slot=4)]
                if cause == "lane":
                    s["hit_lanes"] = [dict(slot=5)]
                if cause == "move":
                    m[36]["world_x"] += 1
                if cause == "visible":
                    m[32]["world_x"] = 1551
                if cause == "one":
                    c[31]["hp"] = 0
                if cause == "fight":
                    m[32]["mode"] = 3
                if cause == "late":
                    s["timer_hint"] = 7
                if cause == "returned":
                    q.entered = True
                if cause == "notice":
                    s["well"] = dict(adou_notice=True)
                if cause == "saved":
                    q.saved = 35
                if cause == "approach":
                    m[32]["world_x"] -= 1
                if cause == "soldier":
                    c[31]["role"] = 59
                if cause == "arrow":
                    s["sprites"].append(next(iter(route.GO_LEFT)))
                if cause == "post":
                    s["well"] = dict(rim=dict(world_x=1962))
                step = q.decide(38 if cause == "gap" else 37, s, c, m)
                self.assertTrue(step is None or step[0] != RIGHT)

    def test_recheck_can_be_interrupted_and_has_a_limit(self):
        for reason in ("alter", "timeout", "guard", "fresh"):
            q, s, c, m = self.early_return()
            for f in range(38):
                step = q.decide(f, s, c, m)
            self.assertEqual(step[0], RIGHT)
            if reason == "alter":
                c[31]["hp"] -= 1
            if reason == "fresh":
                s["enemies"] = [dict(slot=4)]
            if reason == "timeout":
                for t in range(38, 282):
                    q.decide(t, s, c, m)
            stop = 282 if reason == "timeout" else 38
            move = q.decide(stop, s, c, m, guarded=reason == "guard")
            self.assertTrue(move is None or move[0] != RIGHT)
            self.assertNotEqual(q.decide(stop+1, s, c, m) or (0,), (RIGHT, "桥头左侧走不通，回到井边确认救主对话"))

    def test_empty_return_after_fresh_start_needs_visible_direction(self):
        s, c, m, p, e = road(3, phase=1, section=3)
        ai = route.Changban()
        self.assertIsNone(ai.decide(1, s, c, m))
        s["sprites"].append(next(iter(route.GO_LEFT)))
        self.assertEqual(ai.decide(2, s, c, m)[0], LEFT)
        s["boss"] = {"name": "张郃"}
        self.assertIsNone(ai.decide(3, s, c, m))

    def test_short_route_turns_back_on_clear_right_side_before_arrow(self):
        s, c, m, p, e = road(1, phase=1, section=2)
        ai = route.Changban()
        s["camera"]["x"] = 1597
        s["well"] = dict(rim=dict(position_valid=True, world_x=1962, world_y=180))
        m[36].update(world_x=2008, world_y=212)
        s["enemies"] = [e]
        self.assertIsNone(ai.decide(1, s, c, m))
        s["enemies"] = []
        self.assertEqual(ai.decide(2, s, c, m)[0], LEFT)
        m[36]["world_x"] = 1846
        s["sprites"].append([40, 135, 64, 30, 7, 0, 0x56811E])
        self.assertEqual(ai.decide(3, s, c, m)[0], LEFT)
        s.update(well={}, section_signal=3, enemies=[e])
        self.assertIsNone(ai.decide(4, s, c, m))

    def test_short_route_must_not_reverse_at_the_left_lip_on_approach(self):
        s, c, m, p, e = road(2, phase=1, section=2)
        ai = route.Changban()
        s["well"] = dict(rim=dict(position_valid=True, world_x=1962, world_y=180),
                         adou=dict(position_valid=True, world_x=1812, world_y=185))
        m[36].update(world_x=1871, world_y=178)
        self.assertIsNone(ai.decide(0, s, c, m))
        s["well"].pop("adou")
        self.assertIsNone(ai.decide(1, s, c, m))
