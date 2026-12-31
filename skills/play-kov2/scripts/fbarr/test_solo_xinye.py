"""State-only probes for the 204 N solo chapter-two route."""
import struct
import unittest

if __package__:
    from . import kov2_state as state, solo_xinye as route
    from .pgm import A, B, C, D, UP, DOWN, LEFT, RIGHT
else:
    import kov2_state as state
    import solo_xinye as route
    from pgm import A, B, C, D, UP, DOWN, LEFT, RIGHT


def sample(char=1, phase=0, x=220, y=186):
    role = route.reactions.PLAYER_ROLES[char]
    p = dict(character_id=char, hp_pixels=69, lives_with_current=2, position_valid=True,
             center_x=x, lane_y=y, sprite_index=0, item_candidates=[], inventory_slot_count=0)
    s = dict(chapter=2, phase_byte=phase, section_signal=0, players={1:p},
             camera=dict(x=0, y=0), sprites=[(0, 0, 60, 80, 0, 0, 1)])
    c = {36:dict(role=role, form=role, hp=69)}
    m = {36:dict(world_x=x, world_y=y, vertical_offset=0, mode=2)}
    return s, c, m


def fence(char=1):
    s, c, m = sample(char, 5, 784, 243)
    s.update(section_signal=1, camera=dict(x=406, y=19), pause_combat=True)
    s["players"][1].update(position_valid=False, center_x=None, lane_y=None, clipped_edge="bottom")
    s["sprites"] += [(362, 95, 128, 86, 8, 0, 0x78BF9C), (377, 151, 128, 86, 8, 0, 0x78BF9C)]
    return s, c, m


def gate(char=1, slot=1):
    s, c, m = sample(char, 2, 1253, 152)
    s.update(dam=dict(stage=0, xywh=[283, 0, 320, 200]), camera=dict(x=1000, y=0),
             boss=dict(name="曹仁", slot=slot))
    c[slot+27] = dict(role=26, form=26, hp=704)
    m[slot+27] = dict(mode=2, vertical_offset=0, world_x=1100, world_y=214)
    return s, c, m


class XinyeTest(unittest.TestCase):
    @staticmethod
    def _last_seconds(char=16):
        s, c, m = sample(char, 0, 1502, 195)
        s.update(timer_hint=2, camera=dict(x=1086, y=29))
        s["sprites"].append((220, 75, 48, 49, 7, 2, 0x56819A))
        return s, c, m

    def test_up_arrow_precedes_street_signal_only_at_timeout(self):
        for char in range(18):
            s, c, m = self._last_seconds(char)
            ai = route.Xinye()
            for f in range(1, 4):
                s["timer_hint"] = 6 - f
                self.assertIsNone(ai.decide(f, s, c, m))
            s["timer_hint"] = 2
            self.assertEqual(ai.decide(4, s, c, m)[0], LEFT)
            s["sprites"].pop()
            self.assertEqual(ai.decide(5, s, c, m)[0], LEFT)
            m[36]["world_x"] = 1333
            self.assertEqual(ai.decide(6, s, c, m)[0], UP)
            self.assertIsNone(ai.decide(8, s, c, m))

    def test_late_exit_keeps_position_safety_and_arrow_checks(self):
        for reason in ("lit", "unknown", "camera", "wrong", "off", "enemy", "pause", "air", "panel", "player", "party"):
            s, c, m = self._last_seconds()
            if reason == "lit":
                s["xinye_fire"] = True
            elif reason == "unknown":
                s["timer_hint"] = None
            elif reason == "camera":
                del s["camera"]["y"]
            elif reason == "wrong":
                s["sprites"][-1] = (220, 75, 48, 49, 7, 0, 0x56819A)
            elif reason == "off":
                s["camera"]["x"] -= 1
            elif reason == "enemy":
                c[28] = dict(hp=30, role=53)
                m[28] = dict(world_x=1450, world_y=195, mode=3, vertical_offset=0)
                s["enemies"] = [dict(slot=1, center_x=364, lane_y=166, xywh=[350, 125, 28, 41])]
            elif reason == "pause":
                s["pause_combat"] = True
            elif reason == "air":
                m[36]["vertical_offset"] = -20
            elif reason == "panel":
                s["players"][1]["open_panel"] = True
            elif reason == "player":
                s["players"][1]["position_valid"] = False
            elif reason == "party":
                s["players"][2] = s["players"][1].copy()
            self.assertIsNone(route.Xinye().decide(1, s, c, m), reason)

    @staticmethod
    def stuck_at_lower_fence(char=13):
        s, c, m = sample(char, 5, 1155, 244)
        s.update(section_signal=2, camera=dict(x=867, y=20), pause_combat=True)
        s["players"][1].update(position_valid=False, center_x=None, lane_y=None, clipped_edge="bottom")
        s["sprites"] += [(286, 150, 128, 86, 8, 0, 0x78BF9C),
                         (369, 135, 80, 28, 7, 0, 0x5682B5)]
        for i, role, x in ((28, 60, 1357), (30, 59, 1348)):
            c[i] = dict(role=role, hp=22)
            m[i] = dict(world_x=x, world_y=216, mode=2, vertical_offset=0)
        q = route.Xinye()
        q.decide(0, s, c, m)
        q.limits["fence", 1217, 244] = 250
        return q, s, c, m

    def test_bottom_fence_uses_visible_arrow_and_only_after_a_real_stall(self):
        for char in range(18):
            q, s, c, m = self.stuck_at_lower_fence(char)
            for f in range(1, 13):
                self.assertEqual(q.decide(f, s, c, m)[0], UP)
            self.assertEqual(q.decide(13, s, c, m)[0], A)
            s["sprites"].pop(1)
            self.assertEqual(q.decide(14, s, c, m)[0], UP)

    def test_lower_fence_never_overrides_live_threats_or_a_changing_footing(self):
        for reason in ("body", "attack", "unknown", "alert", "arrow", "moved", "room"):
            q, s, c, m = self.stuck_at_lower_fence()
            for f in range(1, 13):
                q.decide(f, s, c, m)
            if reason == "body":
                m[30]["world_x"] = 1230
            elif reason == "attack":
                m[30]["mode"] = 3
            elif reason == "unknown":
                del m[30]
            elif reason == "alert":
                s["edge_attacks"] = [dict(slot=3)]
            elif reason == "arrow":
                s["sprites"].pop()
            elif reason == "moved":
                m[36]["world_x"] -= 1
            else:
                s["section_signal"] = 1
            self.assertEqual(q.decide(13, s, c, m)[0], UP, reason)

    def test_lower_post_escape_after_up_and_attack_failed(self):
        for char in range(18):
            q, s, c, m = self.stuck_at_lower_fence(char)
            m[30]["world_x"] = s["camera"]["x"] + 464
            for f in range(1, 37):
                self.assertEqual(q.decide(f, s, c, m)[0], UP)
            self.assertEqual(q.decide(37, s, c, m)[0], LEFT | UP)
            m[36]["world_x"] -= 12
            s["sprites"].pop()  # the forward arrow blinks
            self.assertEqual(q.decide(38, s, c, m)[0], LEFT | UP)
            m[36]["world_x"] -= 16
            self.assertEqual(q.decide(39, s, c, m)[0], UP)

    def test_lower_post_escape_needs_clear_retreat_and_a_continuous_stall(self):
        for reason in ("attack", "left", "near", "unknown", "gap", "moved", "arrow", "room", "alert", "wall"):
            q, s, c, m = self.stuck_at_lower_fence()
            m[30]["world_x"] = s["camera"]["x"] + 464
            for f in range(1, 37):
                q.decide(f, s, c, m)
            if reason == "attack":
                m[30]["mode"] = 6
            elif reason == "left":
                m[30]["world_x"] = 700
            elif reason == "near":
                m[30]["world_x"] -= 1
            elif reason == "unknown":
                del m[30]
            elif reason == "moved":
                m[36]["world_y"] += 1
            elif reason == "arrow":
                s["sprites"].pop()
            elif reason == "room":
                s["section_signal"] = 1
            elif reason == "alert":
                s["edge_attacks"] = [dict(slot=1)]
            elif reason == "wall":
                s["sprites"].pop(1)
            self.assertNotEqual(q.decide(38 if reason == "gap" else 37, s, c, m)[0], LEFT | UP, reason)

    def test_lower_escape_cannot_keep_backing_into_an_attack_or_hold_forever(self):
        q, s, c, m = self.stuck_at_lower_fence()
        m[30]["world_x"] = s["camera"]["x"] + 464
        for f in range(1, 38):
            step = q.decide(f, s, c, m)
        self.assertEqual(step[0], LEFT | UP)
        m[30]["mode"] = 3
        self.assertEqual(q.decide(38, s, c, m)[0], UP)
        m[30]["mode"] = 2
        retreat = [f for f in range(39, 221) if q.decide(f, s, c, m)[0] == LEFT | UP]
        self.assertEqual(retreat, list(range(75, 95)))

    def test_first_fork_survives_previous_section_counter(self):
        for char in range(18):
            q = route.Xinye()
            s, c, m = sample(char)
            s.update(prompt="dialogue", section_signal=3)
            self.assertIsNone(q.decide(9, s, c, m))
            s["prompt"] = None
            self.assertEqual(q.decide(10, s, c, m)[0], A if char in (6, 15) else UP)
            self.assertIsNone(q.decide(12, s, c, m), "A practice jump must not retain opening progress")

    def test_existing_or_uncertain_dagger_never_forces_roof(self):
        for fields in (dict(weapon_id_hint=route.DAGGER), dict(inventory_slot_count=None),
                       dict(inventory_slot_count=1, item_candidates=[dict(id=route.DAGGER, slot=1, count=1)])):
            q = route.Xinye()
            s, c, m = sample(15)
            s["players"][1].update(fields)
            s["prompt"] = "dialogue"
            q.decide(0, s, c, m)
            s["prompt"] = None
            self.assertEqual(q.decide(1, s, c, m)[0], UP)

    def test_only_a_confirmed_fire_opens_the_roof_turn(self):
        q = route.Xinye()
        s, c, m = sample(6, x=592)
        s["camera"]["x"] = 373
        self.assertIsNone(q.decide(1, s, c, m))
        s["xinye_fire"] = False
        self.assertIsNone(q.decide(2, s, c, m))
        s["xinye_fire"] = True
        self.assertEqual(q.decide(3, s, c, m)[0], UP)

    def test_white_river_independent_of_fire(self):
        for char in range(18):
            q = route.Xinye()
            s, c, m = sample(char, 1)
            s.update(prompt="river_route", pause_combat=True, xinye_fire=True)
            self.assertEqual(q.decide(9, s, c, m)[0], B if char == 3 else A)
            s["choice_marks"] = dict(A=1)
            self.assertEqual(q.decide(10, s, c, m)[0], 0)
            s["choice_marks"] = None
            s["players"][1]["weapon_id_hint"] = route.BOW
            self.assertEqual(q.decide(11, s, c, m)[0], A)

    def test_archers_wait_for_second_forest_wave_before_jars(self):
        for hero in (3, 12):
            s, c, m = sample(hero, 3, 1008, 175)
            s.update(section_signal=3, camera=dict(x=723, y=27))
            q = route.Xinye(weapon_goal=route.BOW)
            c[28] = dict(role=62, hp=5)
            m[28] = dict(world_x=544, mode=2)
            self.assertIsNone(q.decide(1, s, c, m))
            c[28]["hp"] = 0
            self.assertEqual(q.decide(2, s, c, m)[0], RIGHT | UP)
            m[36]["world_x"] = 1041
            # A queued tiger in the following area is not a live bandit.
            c[28].update(role=68, hp=130)
            m[28].update(world_x=1320, mode=0)
            self.assertEqual(q.decide(3, s, c, m)[0], UP)
            s["section_signal"] = 4
            self.assertIsNone(q.decide(4, s, c, m))

    def test_jars_require_unchanged_offstage_panther_and_queued_wave(self):
        for hero in (3, 12):
            for reason in ("clear", "new", "moving", "hurt", "attacking", "in_view",
                           "edge", "late_tiger", "bandit", "airborne", "gap", "unknown"):
                with self.subTest(hero=hero, reason=reason):
                    s, c, m = sample(hero, 3, 1131, 212)
                    s.update(section_signal=3, camera=dict(x=723, y=27))
                    q = route.Xinye(weapon_goal=route.BOW)
                    c[31] = dict(role=69, form=69, hp=112)
                    m[31] = dict(world_x=1243, world_y=200, mode=2, vertical_offset=0)
                    for f in range(1, 31):
                        self.assertIsNone(q.decide(f, s, c, m))
                    for i, x in ((28, 1320), (29, 1416)):
                        c[i] = dict(role=68, form=68, hp=130)
                        m[i] = dict(world_x=x, world_y=181, mode=0, vertical_offset=0)
                    if reason == "new":
                        q = route.Xinye(weapon_goal=route.BOW)
                    elif reason == "moving":
                        m[31]["world_x"] -= 1
                    elif reason == "hurt":
                        c[31]["hp"] -= 1
                    elif reason == "attacking":
                        m[31]["mode"] = 3
                    elif reason == "in_view":
                        s["camera"]["x"] = 818
                    elif reason == "edge":
                        s["edge_attacks"] = [dict(slot=4)]
                    elif reason == "late_tiger":
                        m[28]["mode"] = 2
                    elif reason == "bandit":
                        c[32] = dict(role=62, hp=82)
                        m[32] = dict(world_x=1111, world_y=212, mode=1, vertical_offset=-240)
                    elif reason == "airborne":
                        m[31]["vertical_offset"] = -1
                    elif reason == "unknown":
                        s["sprites"] = []
                    step = q.decide(32 if reason == "gap" else 31, s, c, m)
                    if reason == "clear":
                        self.assertEqual(step[0], route.LEFT | UP)
                    else:
                        self.assertIsNone(step)

    def test_jars_wait_for_a_bandit_getting_up_and_running_back_from_the_left(self):
        for hero in (3, 12):
            s, c, m = sample(hero, 3, 890, 244)
            s.update(section_signal=3, camera=dict(x=612, y=27))
            q = route.Xinye(weapon_goal=route.BOW)
            c[28] = dict(role=62, hp=19)
            m[28] = dict(world_x=417, mode=8, vertical_offset=0)
            self.assertEqual(q.decide(10, s, c, m)[0], RIGHT | UP)
            m[28]["mode"] = 2
            self.assertIsNone(q.decide(11, s, c, m))
            m[28]["world_x"] = 421
            self.assertIsNone(q.decide(12, s, c, m))
            # No more signs of movement. A stale slot cannot lock this gate.
            self.assertEqual(q.decide(13, s, c, m)[0], RIGHT | UP)
            c[28]["hp"] = 0
            m[28]["world_x"] = 425
            self.assertEqual(q.decide(14, s, c, m)[0], RIGHT | UP)

    def test_returning_bandit_requires_consecutive_live_observations_near_the_bank(self):
        s, c, m = sample(12, 3, 890, 244)
        s.update(section_signal=3, camera=dict(x=612, y=27))
        q = route.Xinye(weapon_goal=route.BOW)
        c[28] = dict(role=62, hp=19)
        m[28] = dict(world_x=417, mode=8, vertical_offset=0)
        q.decide(10, s, c, m)
        m[28].update(world_x=421, mode=2)
        self.assertEqual(q.decide(18, s, c, m)[0], RIGHT | UP)
        for f, x in enumerate((417, 190, 196), 19):
            m[28]["world_x"] = x
            self.assertEqual(q.decide(f, s, c, m)[0], RIGHT | UP)

    def test_no_jar_detour_for_other_heroes_full_bags_or_uncontrolled_seats(self):
        for hero in (3, 0):
            s, c, m = sample(hero, 3, 1008, 175)
            s.update(section_signal=3, camera=dict(x=723, y=27))
            if hero == 3:
                s["players"][1].update(weapon_id_hint=route.BOW)
            self.assertIsNone(route.Xinye().decide(1, s, c, m))
        s, c, m = sample(3, 3, 1008, 175)
        s.update(section_signal=3, camera=dict(x=723, y=27))
        p = s["players"][1]
        p.update(item_candidates=[dict(slot=j+1, id=f"0x02{j+30:02X}", count=1) for j in range(8)],
                 inventory_slot_count=8)
        self.assertIsNone(route.Xinye().decide(1, s, c, m))
        p.update(item_candidates=[], inventory_slot_count=0)
        s["players"][2] = dict(character_id=0)
        self.assertIsNone(route.Xinye().decide(1, s, c, m))
        del s["players"][2]
        self.assertIsNone(route.Xinye(upper=False).decide(1, s, c, m))

    def test_archer_aims_at_upper_right_iron_box_not_nearby_wood(self):
        for hero, skill in ((3, "追风劈月"), (12, "追魂劈")):
            x, y = (365, 204) if hero == 3 else (285, 208)
            s, c, m = sample(hero, 7, x, y)
            q = route.Xinye(weapon_goal=route.BOW)
            s["chests"] = [dict(world_x=443, world_y=234, style="wood")]
            self.assertIsNone(q.decide(1, s, c, m))
            q.room_at = -200
            self.assertIsNone(q.decide(2, s, c, m))
            s["chests"].append(dict(world_x=439, world_y=204, style="iron", source="baihe_bow"))
            expected = [DOWN]*3 + [DOWN | RIGHT]*3 + [RIGHT | A]*3
            if hero == 12:
                expected = [A, A, 0, 0] + expected
            stop = 3 + len(expected)
            keys = [q.decide(f, s, c, m) for f in range(3, stop)]
            self.assertEqual([k for k, _ in keys], expected)
            self.assertTrue(all(skill in description for _, description in keys))
            s["players"][1].update(weapon_id_hint=route.BOW)
            self.assertEqual(q.decide(stop, s, c, m)[0], 0)
            self.assertEqual(q.decide(stop+1, s, c, m)[0], DOWN | LEFT)

    def test_hidden_archer_rechecks_the_iron_box_before_and_during_the_swing(self):
        for interrupt in ("lid", "hurt", "air"):
            s, c, m = sample(12, 7, 285, 208)
            s["chests"] = [dict(source="baihe_bow", world_x=439, world_y=204, style="iron")]
            q = route.Xinye(weapon_goal=route.BOW)
            q.decide(0, s, c, m)
            q.room_at = -200
            self.assertEqual([q.decide(f, s, c, m)[0] for f in (1, 2, 3)], [0, 0, A])
            m[36]["mode"] = 3
            self.assertEqual([q.decide(f, s, c, m)[0] for f in (4, 5, 6, 7)], [A, 0, 0, DOWN])
            if interrupt == "lid":
                s["chests"] = []
            elif interrupt == "hurt":
                c[36]["hp"] -= 1
            else:
                m[36]["vertical_offset"] = -3
            self.assertEqual(q.decide(8, s, c, m)[0], 0)
            self.assertIsNone(q.cast)

    def test_hidden_archer_leaves_the_swing_to_combat_while_thieves_are_arriving(self):
        s, c, m = sample(12, 7, 285, 208)
        s["chests"] = [dict(source="baihe_bow", world_x=439, world_y=204, style="iron")]
        c[28] = dict(role=62, hp=82)
        m[28] = dict(mode=1, world_x=310, world_y=187, vertical_offset=-145)
        q = route.Xinye(weapon_goal=route.BOW)
        q.decide(2, s, c, m)
        q.room_at = -200
        self.assertIsNone(q.decide(3, s, c, m))
        c[28]["hp"] = 0
        self.assertEqual(q.decide(4, s, c, m)[0], A)

    def test_bandit_room_recognizes_only_the_intact_1p_box(self):
        ram = bytearray(0x20000)
        ram[0x13DDA] = 1
        pos = 0x17C76
        depths = {pos: 204}
        queue = {bytes(10): 0}
        def read(shape=0x77A066, p=8, x=407):
            rows = [(x, 154, 64, 29, p, 0, shape)]
            return state._chests(bytes(ram), rows, depths, queue, 0, 30, (2, 7))
        self.assertEqual(read()[0]["source"], "baihe_bow")
        self.assertEqual(read(x=406)[0]["world_x"], 438)
        self.assertFalse(read(0x77A0DE))
        self.assertFalse(read(x=419))
        self.assertFalse(read(p=7))
        depths[pos] = 234
        self.assertFalse(read())
        depths[pos] = 204
        ram[0x13DDA+0x406] = 1
        self.assertFalse(read())

    def test_upstream_cao_ren_requires_body_shadow_and_both_bar_parts(self):
        for wave, layer, hp, body in ((4, 2, 704, 0x25), (5, 2, 653, 0x25),
                                      (5, 1, 227, 0x24), (6, 1, 12, 0x25)):
            packet = bytearray(0x20000)
            packet[0x13DDA], packet[0x13AD0] = 88, 3
            packet[0x11082], packet[0x17100] = 2, 1
            packet[0x16E21], packet[0x17121] = body, 0x26
            struct.pack_into(">H", packet, 0x13DC8, wave)
            struct.pack_into(">BBH", packet, 0x1124C, 2, layer, hp)
            width = hp - (layer-1)*352
            address = 0x905A2C if layer == 2 else 0x90592C
            struct.pack_into(">I", packet, 0x11088, address+width//8*4)
            packet[0x11084] = width % 8
            self.assertEqual(state._boss(packet, 2), dict(name="曹仁", hp_pixels=hp,
                                                         hp_width=704, slot=None))
            for i, value in ((0x16E21, 0x53), (0x17121, 0x54), (0x13DC9, 3),
                             (0x13DDA+0x406, 88), (0x11250, 2), (0x11084, (width+1) % 8)):
                other = packet.copy()
                other[i] = value
                self.assertIsNone(state._boss(other, 2))
            packet[0x13AD0] = 2
            packet[0x16E21] = 0
            self.assertEqual(state._boss(packet, 2)["hp_pixels"], hp)

    def test_later_frontline_bow_keeps_only_the_observed_solo_owner(self):
        packet = bytearray(0x20000)
        struct.pack_into(">IIHH", packet, 0xDB86, 0x386D00, 0xA00000, 2, 0x200)
        packet[0x13DDA] = 88
        for chapter in (2, 3, 4, 5, 6, 7, 8):
            packet[0x13AD1] = chapter
            self.assertEqual(state._weapon_id_hint(packet, 0, 3, [], {}, []), "0x0246")
        packet[0x13AD1] = 3
        for off, value in ((0x13DDA, 0), (0x13DDA+0x406, 88), (0x13AD1, 1), (0xDB91, 1)):
            other = packet.copy()
            other[off] = value
            self.assertIsNone(state._weapon_id_hint(other, 0, 3, [], {}, []))
        packet[0x11534] = 1
        self.assertIsNone(state._weapon_id_hint(packet, 0, 3,
                                               [dict(id="0x0246", count=1)], {}, []))

    def test_bandit_flash_and_arrival_do_not_consume_exchange_attempts(self):
        s, c, m = sample(3, 7, 423, 213)
        s["players"][1].update(weapon_id_hint="0x0244", inventory_slot_count=1,
                               item_candidates=[dict(id=route.BOW, slot=1, count=1)],
                               panel_closed=True)
        c[31] = dict(role=62, hp=82)
        m[31] = dict(mode=1, world_x=50, world_y=230, vertical_offset=-140)
        q = route.Xinye()
        for f in range(16):
            q.decide(f, s, c, m)
        self.assertEqual(q.equipment.attempts, 0)
        c[31]["hp"] = 0
        for f in range(16, 40):
            s["enemies"] = [dict(slot=4)] if f % 8 < 4 else []
            q.decide(f, s, c, m)
        self.assertEqual(q.equipment.attempts, 0)
        s["enemies"] = []
        for f in range(40, 52):
            q.decide(f, s, c, m)
        self.assertEqual(q.equipment.attempts, 1)

    def test_flickering_exit_and_restored_side(self):
        q = route.Xinye()
        s, c, m = sample(2, x=1352)
        s.update(section_signal=1, exit_hint=dict(direction="up", world_x=1330))
        self.assertEqual(q.decide(120, s, c, m)[0], LEFT)
        s["exit_hint"] = None
        m[36]["world_x"] = 1335
        self.assertEqual(q.decide(121, s, c, m)[0], UP)
        s["phase_byte"] = 5
        self.assertIsNone(q.decide(122, s, c, m))
        s["phase_byte"] = 0
        self.assertIsNone(q.decide(123, s, c, m))

    def test_clipped_player_may_attack_confirmed_fence_only(self):
        q = route.Xinye()
        s, c, m = fence()
        self.assertEqual(q.decide(0, s, c, m)[0], A)
        s["position_suspended"] = True
        self.assertIsNone(q.decide(1, s, c, m))
        s["position_suspended"] = False
        s["players"][1]["open_panel"] = "items"
        self.assertIsNone(q.decide(2, s, c, m))
        s["players"][1]["open_panel"] = None
        s["sprites"] = []
        self.assertEqual(q.decide(3, s, c, m)[0], UP)
        c[36]["form"] = 39
        self.assertIsNone(q.decide(4, s, c, m))

    def test_between_two_fences_align_with_nearest(self):
        s, c, m = fence(2)
        s["pause_combat"] = False
        s["players"][1].update(position_valid=True, clipped_edge=None)
        m[36].update(world_x=782, world_y=215)
        self.assertEqual(route.Xinye().decide(0, s, c, m)[0], UP)

    def test_upper_mobile_cart_visits_the_fence_while_pang_tong_is_busy(self):
        for char in (7, 16):
            q = route.Xinye()
            s, c, m = sample(char, 5, 773, 205)
            s.update(section_signal=1, camera=dict(x=487, y=33))
            p = s["players"][1]
            p.update(weapon_id_hint="0x0251", center_x=286, lane_y=172)
            s["sprites"] += [(281, 81, 128, 86, 8, 0, 0x78BF9C),
                             (411, 170, 144, 42, 6, 1, 0x7842D4),
                             (404, 107, 144, 42, 6, 1, 0x7842D4)]
            m[36]["mode"] = 3
            self.assertIsNone(q.decide(0, s, c, m))
            s["sprites"].pop()  # Upper cart flickers while the lower one remains.
            m[36]["mode"] = 2
            self.assertEqual(q.decide(1, s, c, m)[0], UP)
            m[36]["world_y"] = 193
            self.assertEqual(q.decide(2, s, c, m)[0], RIGHT | A)
            s.update(drops=[dict(item_id=route.KNIFE, center_x=286, lane_y=172)])
            self.assertIn("拾取巫刀", q.decide(3, s, c, m)[1])
            self.assertNotIn("小弩车", q.decide(5, {**s, "drops":[]}, c, m)[1])
            self.assertIsNone(q.knife_cart)

    def test_late_cart_on_same_line_extends_only_one_last_attack(self):
        for reason in ("ok", "old", "low", "early", "wrong", "stale", "left", "role"):
            s, c, m = sample(7 if reason == "role" else 16, 5, 886, 190)
            s.update(section_signal=1, camera=dict(x=470, y=33))
            p = s["players"][1]
            p.update(weapon_id_hint="0x0251", center_x=416, lane_y=157)
            q = route.Xinye()
            q.role = c[36]["role"]
            q.knife_fence = (0, 832, 188)
            x = 120 if reason == "left" else 413
            shape = 0x7848D5 if reason == "wrong" else 0x7842D4
            s["sprites"] += [(x, 162 if reason == "low" else 115, 144, 42, 6, 1, shape)]
            q._knife(280 if reason == "early" else 324, s, p, m[36])
            s["sprites"].pop()
            if reason == "stale":
                m[36]["world_y"] = 225
            result = q._knife(373 if reason == "old" else 330, s, p, m[36])
            if reason == "ok":
                self.assertEqual(result[0], RIGHT | A)
                s["drops"] = [dict(item_id=route.KNIFE, center_x=411, lane_y=156)]
                self.assertIn("拾取巫刀", q._knife(368, s, p, m[36])[1])
                s["drops"] = []
                self.assertIsNone(q._knife(378, s, p, m[36]))
            else:
                self.assertIsNone(result, reason)

    def test_hidden_pang_tong_can_reach_the_fences_before_the_cart(self):
        s, c, m = sample(16, 5, 754, 205)
        s.update(section_signal=1, camera=dict(x=340, y=33))
        p = s["players"][1]
        p.update(weapon_id_hint="0x0251", center_x=414, lane_y=172)
        s["sprites"] += [(428, 81, 128, 86, 8, 0, 0x78BF9C),
                         (443, 137, 128, 86, 8, 0, 0x78BF9C)]
        q = route.Xinye()
        self.assertEqual(q.decide(0, s, c, m)[0], UP)
        self.assertEqual(q.knife_fence, (0, 832, 188))
        m[36].update(world_x=778, world_y=190)
        del s["sprites"][-2:]
        self.assertEqual(q.decide(1, s, c, m)[0], RIGHT | A)
        s["drops"] = [dict(item_id=route.KNIFE, center_x=414, lane_y=172)]
        self.assertIn("拾取巫刀", q.decide(2, s, c, m)[1])
        s["drops"] = []
        self.assertIsNone(q._knife(330, s, p, m[36]))
        q.decide(5, s, c, m)
        self.assertIsNone(q.knife_fence)

    def test_ordinary_pang_tong_in_front_of_both_fences_before_the_cart(self):
        s, c, m = sample(7, 5, 758, 205)
        s.update(section_signal=1, camera=dict(x=397, y=33))
        p = s["players"][1]
        p.update(weapon_id_hint="0x0251", center_x=361, lane_y=172)
        s["sprites"] += [(371, 81, 128, 86, 8, 0, 0x78BF9C),
                         (386, 137, 128, 86, 8, 0, 0x78BF9C)]
        q = route.Xinye()
        self.assertEqual(q.decide(0, s, c, m)[0], UP)
        self.assertEqual(q.knife_fence, (0, 832, 188))
        m[36]["world_y"] = 189
        self.assertEqual(q.decide(1, s, c, m)[0], RIGHT | A)
        s["drops"] = [dict(item_id=route.KNIFE, center_x=361, lane_y=156)]
        self.assertIn("拾取巫刀", q.decide(2, s, c, m)[1])
        s["drops"] = []
        self.assertIsNone(q._knife(330, s, p, m[36]))

    def test_no_early_pang_tong_swing_without_the_near_paired_gate(self):
        for x, y, low in ((745, 205, True), (758, 195, True),
                          (758, 226, True), (758, 205, False)):
            s, c, m = sample(7, 5, x, y)
            s.update(section_signal=1, camera=dict(x=397, y=33))
            s["players"][1].update(weapon_id_hint="0x0251", center_x=x-397, lane_y=y-33)
            s["sprites"].append((371, 81, 128, 86, 8, 0, 0x78BF9C))
            if low:
                s["sprites"].append((386, 137, 128, 86, 8, 0, 0x78BF9C))
            q = route.Xinye()
            q.decide(0, s, c, m)
            self.assertIsNone(q.knife_fence)

    def test_only_hidden_pang_tong_anticipates_the_paired_edge_fences(self):
        for hero, x, low_y, weapon in ((7, 754, 137, "0x0251"), (16, 723, 137, "0x0251"),
                                       (16, 754, 113, "0x0251"), (16, 754, 137, "0x0252")):
            s, c, m = sample(hero, 5, x, 205)
            s.update(section_signal=1, camera=dict(x=340, y=33))
            s["players"][1].update(weapon_id_hint=weapon, center_x=x-340, lane_y=172)
            s["sprites"] += [(428, 81, 128, 86, 8, 0, 0x78BF9C),
                             (443, low_y, 128, 86, 8, 0, 0x78BF9C)]
            q = route.Xinye()
            q.decide(0, s, c, m)
            self.assertIsNone(q.knife_fence)

    def test_no_knife_pursuit_for_wrong_cart_bag_or_equipment(self):
        for char, weapon, size, fine in (
                (7, None, 0, True), (16, "0x0252", 0, True), (7, "0x0253", 0, True),
                (7, "0x0251", None, True), (7, "0x0251", 0, False),
                (2, "0x0242", 0, True)):
            q = route.Xinye()
            s, c, m = sample(char, 5, 773, 205)
            s.update(section_signal=1, camera=dict(x=487, y=33))
            s["players"][1].update(weapon_id_hint=weapon, inventory_slot_count=size)
            s["sprites"] += [(281, 81, 128, 86, 8, 0, 0x78BF9C),
                             (404, 107 if fine else 170, 144, 42, 6, 1, 0x7842D4)]
            q.decide(0, s, c, m)
            self.assertIsNone(q.knife_cart)

    def test_fence_and_soldier_on_opposite_sides(self):
        s, c, m = fence(5)
        s["pause_combat"] = False
        s["players"][1].update(position_valid=True, clipped_edge=None)
        m[36].update(world_x=785, world_y=204)
        s["enemies"] = [dict(slot=3, center_x=386, lane_y=185, xywh=(356, 105, 60, 80))]
        c[30] = dict(role=60, hp=59)
        m[30] = dict(world_x=897, world_y=194, vertical_offset=0, mode=2)
        q = route.Xinye()
        self.assertEqual(q.decide(0, s, c, m)[0], A)
        m[30]["world_x"] = 742
        self.assertIsNone(q.decide(1, s, c, m))

    def test_gate_requires_both_role_and_nameplate(self):
        s, c, m = gate()
        q = route.Xinye()
        s["boss"]["slot"] = 2
        self.assertIsNone(q.decide(17, s, c, m))
        s["boss"]["slot"] = 1
        c[28]["form"] = 29
        self.assertIsNone(q.decide(18, s, c, m))
        c[28]["form"] = 26
        self.assertEqual(q.decide(19, s, c, m)[0], DOWN)
        s["dam"]["stage"] = 3
        self.assertIsNone(q.decide(20, s, c, m))

    def test_gate_roles_use_a_not_b_and_stop_on_timeout(self):
        for char in range(18):
            s, c, m = gate(char, 2)
            m[36]["world_x"] = 1234 if char in (2, 11) else 1253
            q = route.Xinye()
            values = [q.decide(f, s, c, m) for f in range(301)]
            self.assertTrue(any(o and o[0] & A for o in values))
            self.assertFalse(any(o and o[0] & B for o in values))
            self.assertIsNone(values[-1])

    def test_wait_for_cao_ren_then_escape_his_original_lane(self):
        s, c, m = gate(1, 2)
        m[29].update(mode=1, vertical_offset=-80)
        q = route.Xinye()
        for i in range(29):
            self.assertEqual(q.decide(i, s, c, m)[0], 0)
        self.assertEqual(q.decide(29, s, c, m)[0], DOWN)
        c[29]["hp"] = 0
        self.assertIsNone(q.decide(30, s, c, m))

    def test_lower_dam_with_only_visible_body_returns_attack(self):
        s, c, m = gate(6)
        q = route.Xinye()
        s["dam"].update(stage=2, xywh=[211, 13, 320, 200])
        s.update(camera=dict(x=1072, y=4), pause_combat=True)
        s["players"][1].update(clipped_edge="bottom", position_valid=False, center_x=None, lane_y=None)
        m[36].update(world_x=1468, world_y=228)
        c[28]["hp"] = 619
        self.assertEqual(q.decide(8, s, c, m)[0], RIGHT | A)
        s["dam"]["stage"] = 3
        self.assertIsNone(q.decide(9, s, c, m))
        s["dam"]["stage"] = 2
        s["position_suspended"] = True
        self.assertIsNone(q.decide(10, s, c, m))

    def test_refuse_wrong_seat_and_unsupported_rooms(self):
        s, c, m = fence()
        s["players"][2] = s["players"].pop(1)
        self.assertIsNone(route.Xinye().decide(5, s, c, m))
        s, c, m = gate()
        s["chapter"] = 3
        self.assertIsNone(route.Xinye().decide(6, s, c, m))

    def test_eagle_requires_visible_inbound_body_then_real_drop(self):
        s, c, m = sample(6, 4, x=576)
        s["camera"].update(x=162, y=33)
        q = route.Xinye()
        s["sprites"].append((85, 25, 68, 44, 25, 1, 0x54CC30))
        self.assertIsNone(q.decide(0, s, c, m))
        s["sprites"][-1] = (85, 25, 68, 44, 25, 0, 0x54CC30)
        self.assertEqual(q.decide(1, s, c, m)[0], 0)
        s["sprites"][-1] = (173, -4, 68, 44, 25, 0, 0x54CA61)
        self.assertEqual(q.decide(2, s, c, m)[0], LEFT)
        s["drops"] = [dict(item_id=route.DAGGER, center_x=438, lane_y=186)]
        self.assertEqual(q.decide(3, s, c, m)[0], LEFT)
        s["players"][1].update(inventory_slot_count=1, item_candidates=[
            dict(slot=1, id=route.DAGGER, count=1)])
        self.assertIsNone(q.decide(4, s, c, m))

    def test_early_eagle_approach_is_opt_in_and_only_for_a_missing_dagger(self):
        for char in range(18):
            s, c, m = sample(char, 4, x=350, y=195)
            s["camera"]["x"] = 63
            s["sprites"].append((-67, 21, 68, 44, 25, 0, 0x54CC30))
            old = route.Xinye()
            self.assertIsNone(old.decide(0, s, c, m))
            del old.eagle_approach
            self.assertIsNone(old.decide(2, s, c, m))
            q = route.Xinye(eagle_approach=True)
            v = q.decide(0, s, c, m)
            if char not in (6, 15):
                self.assertIsNone(v)
                continue
            self.assertEqual(v[0], UP)
            self.assertEqual(q.decide(4, s, c, m)[0], UP)
            s["players"][1]["weapon_id_hint"] = route.DAGGER
            self.assertIsNone(q.decide(5, s, c, m))
            s["players"][1]["weapon_id_hint"] = None
            m[36]["world_y"] = 190
            self.assertEqual(q.decide(6, s, c, m)[0], 0)
            s["sprites"][-1] = (39, 22, 68, 44, 25, 0, 0x54CA61)
            self.assertEqual(q.decide(7, s, c, m)[0], LEFT)

    def test_low_lane_requires_a_safe_distant_inbound_eagle_and_times_out(self):
        s, c, m = sample(15, 4, x=350, y=195)
        s["camera"]["x"] = 63
        q = route.Xinye(eagle_approach=True)
        self.assertIsNone(q.decide(0, s, c, m))
        s["sprites"].append((-67, 21, 68, 44, 25, 1, 0x54CC30))
        self.assertIsNone(q.decide(1, s, c, m))
        s["sprites"][-1] = (8, 21, 68, 44, 25, 0, 0x54CC30)
        self.assertIsNone(q.decide(2, s, c, m))
        s["sprites"][-1] = (-67, 21, 68, 44, 25, 0, 0x54CC30)
        s["edge_attacks"] = [dict(slot=2)]
        self.assertIsNone(q.decide(3, s, c, m))
        s["edge_attacks"] = []
        m[36]["vertical_offset"] = -12
        self.assertIsNone(q.decide(4, s, c, m))
        m[36]["vertical_offset"] = 0
        self.assertIsNone(q._eagle(5, s, s["players"][1], m[36], [dict(slot=2)]))
        self.assertTrue(all(q.decide(i, s, c, m)[0] == UP for i in range(5, 29)))
        self.assertIsNone(q.decide(29, s, c, m))

    def test_solo_pilot_routes_both_diao_chans_by_mode(self):
        if __package__:
            from .live_solo import Pilot
        else:
            from live_solo import Pilot
        for mode, char, approach in (("N", 6, True), ("N", 15, True),
                                     ("R", 6, True), ("R", 15, True)):
            with self.subTest(mode=mode, char=char):
                s, c, m = sample(char, 4, x=350, y=195)
                s["camera"]["x"] = 63
                s["sprites"].append((-67, 21, 68, 44, 25, 0, 0x54CC30))
                s.update(chapter_signal=2, enemies=[], drops=[], chests=[], edge_attacks=[],
                         prompt=None, transition=None, boss=None, second_boss=None,
                         pause_combat=False, position_suspended=False)
                s["players"][1].update(weapon_id_hint="0x024E", gauge_full=0, hp_width=88)
                pilot = Pilot(mode=mode)
                keys = pilot.decide(1, s, c, m)
                self.assertEqual(pilot.city.eagle_approach, approach)
                if approach:
                    self.assertEqual(keys, (UP,))
                else:
                    self.assertIsNone(pilot.route)

    def test_cart_needs_its_crew_not_a_wreck(self):
        s, c, m = sample(7, 5, x=1240, y=174)
        s["camera"]["x"] = 900
        s["section_signal"] = 2
        s["sprites"].append((300, 131, 128, 50, 8, 0, 0x77A040))
        q = route.Xinye()
        self.assertIsNone(q.decide(0, s, c, m))
        s["sprites"].append((396, 126, 64, 48, 25, 0, 0x4D2180))
        self.assertEqual(q.decide(1, s, c, m)[0], RIGHT | A)
        s["sprites"].pop()
        self.assertIsNone(q.decide(2, s, c, m))

    def test_room_does_not_pursue_box_indefinitely(self):
        s, c, m = sample(1, 6, x=225)
        s["chests"] = [dict(world_x=259, world_y=186)]
        q = route.Xinye()
        self.assertEqual(q.decide(0, s, c, m)[0], A)
        for frame in range(1, 780):
            q.decide(frame, s, c, m)
        self.assertEqual(q.decide(780, s, c, m)[0], DOWN)

    def test_roof_exit_down_arrow_survives_blink(self):
        s, c, m = sample(6, 4, x=1502, y=204)
        s.update(section_signal=2, camera=dict(x=1086, y=29))
        s["sprites"].append((364, 145, 48, 49, 7, 0, 0x56819A))
        q = route.Xinye()
        self.assertEqual(q.decide(0, s, c, m)[0], LEFT)
        s["sprites"].pop()
        m[36]["world_x"] = 1475
        self.assertEqual(q.decide(1, s, c, m)[0], DOWN)


class SoloWeiShipTest(unittest.TestCase):
    @staticmethod
    def panel(section, layer, hp):
        packet = bytearray(0x20000)
        packet[0x13DDA] = 112
        packet[0x13AD0] = 15
        packet[0x11082] = 2
        packet[0x17100] = 1
        packet[0x16E85], packet[0x1712B] = 0x2A, 0x2B
        struct.pack_into(">H", packet, 0x13DC8, section)
        struct.pack_into(">BBH", packet, 0x1124C, 3, layer, hp)
        width = hp - (layer - 1) * 352
        origin = 0x905A2C if layer == 2 else 0x90592C
        struct.pack_into(">I", packet, 0x11088, origin + width // 8 * 4)
        packet[0x11084] = width % 8
        return packet

    def test_niu_jin_after_solo_gangway_requires_one_seat_and_valid_bar(self):
        for section, layer, hp in ((3, 2, 363), (4, 1, 300)):
            packet = self.panel(section, layer, hp)
            self.assertEqual(state._boss(packet, 4), dict(name="牛金", hp_pixels=hp,
                                                         hp_width=1056, slot=None))
            for offset, value in ((0x13DDA, 0), (0x13DDA + 0x406, 112),
                                  (0x13DDA + 0x80C, 112), (0x13DDA + 0xC12, 112),
                                  (0x13DC9, 2), (0x13AD0, 12), (0x11082, 0),
                                  (0x17100, 0), (0x16E85, 0x50), (0x1712B, 0x50),
                                  (0x1124C, 2), (0x11084, 7)):
                with self.subTest(section=section, offset=offset):
                    negative = packet.copy()
                    negative[offset] = value
                    self.assertIsNone(state._boss(negative, 4))


    def test_zhang_he_late_bridge_bar_does_not_change_combat_assignment(self):
        for hp, group, palette in ((28, 0x2E, 12), (1, 0xAF, 9), (352, 0x2F, 12)):
            packet = self.panel(8, 1, hp)
            packet[0x13AD0:0x13AD2] = bytes((1, 3))
            packet[0x1124C] = 2
            packet[0x16E21], packet[0x17121] = group, 0x30
            packet[0x1141A:0x1141C] = bytes((1, 1))
            struct.pack_into(">HhI", packet, 0xF902, 0x0201, 151, 0x816E1C)
            rows = [(288, 125, 144, 94, palette, 0, (group & 0x7F) << 16)]
            for visible in (True, False):
                player = dict(xywh=[160, 148, 80, 76], character_id=17, open_panel=False, gauge_full=1)
                queue = {bytes(packet[0x16E1C:0x16E26]): 0} if visible else {}
                s = state._scene(bytes(packet), rows, {1: player}, queue, [])
                self.assertEqual(s["observed_boss_panel"], dict(
                    name="张郃", panel="lower", hp_pixels=hp, hp_width=704, slot=1) if visible else None)
                self.assertFalse(s["boss"] or s["second_boss"])
                self.assertEqual([(e["slot"], e["is_boss"]) for e in s["enemies"]],
                                 [(1, False)] if visible else [])

    def test_zhang_he_late_bridge_rejects_other_panels_and_layouts(self):
        packet = self.panel(8, 1, 28)
        packet[0x13AD0:0x13AD2] = bytes((1, 3))
        packet[0x1124C] = 2
        packet[0x16E21], packet[0x17121] = 0x2E, 0x30
        self.assertIsNotNone(state._observed_boss_panel(packet, 3, 1))
        for offset, value in ((0x13DDA, 0), (0x13DDA+0x406, 112), (0x13DC9, 7), (0x13DC9, 9),
                              (0x17100, 2), (0x11082, 0), (0x1124C, 1), (0x1124D, 2),
                              (0x11250, 2), (0x1141D, 1), (0x16E21, 0x30), (0x17121, 0x31),
                              (0x11084, 5), (0x1108B, 0x40)):
            with self.subTest(offset=offset, value=value):
                other = packet.copy()
                other[offset] = value
                self.assertIsNone(state._observed_boss_panel(other, 3, 1))
        for hp in (0, 353):
            other = packet.copy()
            struct.pack_into(">H", other, 0x1124E, hp)
            self.assertIsNone(state._observed_boss_panel(other, 3, 1))
        self.assertIsNone(state._observed_boss_panel(packet, 3, 2))
        self.assertIsNone(state._observed_boss_panel(packet, 4, 1))

    def test_late_ship_bar_requires_gan_ning_body_and_never_assigns_a_target(self):
        for section, active, count, hp, shape in ((5, 2, 1, 525, 0x32AD2D),
                                                   (5, 2, 1, 447, 0x331A9E),
                                                   (6, 1, 2, 171, 0x34072C)):
            packet = self.panel(section, active, hp)
            packet[0x13AD0:0x13AD2] = bytes((10, 4))
            packet[0x17100], packet[0x1124C] = count, 2
            packet[0x16E21:0x16E24] = shape.to_bytes(3, "big")
            packet[0x17121:0x17124] = bytes.fromhex("345C5A")
            struct.pack_into(">HhI", packet, 0xF902, 0x0201, 151, 0x816E1C)
            queue = {bytes(packet[0x16E1C:0x16E26]): 0}
            for sprite in (shape, None, 0x345C5A, 0x3256BB, 0x2E3815):
                player = dict(xywh=[160, 148, 80, 76], character_id=17, open_panel=False, gauge_full=0)
                rows = [(100, 100, 80, 80, 12, 0, sprite)] if sprite else []
                s = state._scene(bytes(packet), rows, {1: player}, queue if sprite else {}, [])
                self.assertEqual(s["observed_boss_panel"], dict(
                    name="甘宁", panel="lower", hp_pixels=hp, hp_width=704, slot=1) if sprite == shape else None)
                self.assertFalse(s["boss"] or s["second_boss"] or any(e["is_boss"] for e in s["enemies"]))
            for offset, value in ((0x13DDA, 0), (0x13DDA+0x406, 112), (0x13DC9, 4), (0x13DC9, 7),
                                  (0x17100, 3-count), (0x11082, 0), (0x1124C, 3), (0x1124D, 3-active),
                                  (0x11250, 2), (0x1141A, 1), (0x1141D, 1), (0x16E21, 0x2E),
                                  (0x17121, 0x30), (0x11084, 12), (0x1124E, 6)):
                with self.subTest(section=section, offset=offset):
                    other = packet.copy()
                    other[offset] = value
                    self.assertIsNone(state._observed_boss_panel(other, 4, 10))
            self.assertIsNone(state._observed_boss_panel(packet, 4, 9))

    def test_jiangxia_sima_yi_panel_is_not_an_offscreen_attack_target(self):
        for section, hp, group in ((2, 704, 0x21), (2, 690, 0xA2), (3, 658, 0x22)):
            packet = self.panel(section, 2, hp)
            packet[0x13AD0:0x13AD2] = bytes((2, 3))
            packet[0x1124C] = 2
            packet[0x16E21], packet[0x17121] = group, 0x23
            player = dict(xywh=[160, 148, 80, 76], character_id=16, open_panel=False, gauge_full=0)
            s = state._scene(bytes(packet), [], {1: player}, {}, [])
            self.assertEqual(s["observed_boss_panel"], dict(
                name="司马懿", panel="lower", hp_pixels=hp, hp_width=704, slot=None))
            self.assertFalse(s["boss"] or s["second_boss"] or s["enemies"])
            for offset, value in ((0x16E21, 0x23), (0x16E21, 0x4F), (0x17121, 0x4A),
                                  (0x11082, 0), (0x17100, 0), (0x11250, 2), (0x1141A, 3),
                                  (0x1124C, 3), (0x1124D, 1), (0x13DC9, 4), (0x11084, 10),
                                  (0x13DDA, 0), (0x13DDA+0x406, 112)):
                with self.subTest(section=section, hp=hp, offset=offset, value=value):
                    other = packet.copy()
                    other[offset] = value
                    self.assertIsNone(state._observed_boss_panel(other, 3, 2))
            self.assertIsNone(state._observed_boss_panel(packet, 3, 1))

    def test_xu_huang_third_row_is_observation_only(self):
        for hp, shape in ((762, 0x39), (711, 0x3A), (705, 0x38), (1056, 0xB9)):
            packet = self.panel(2, 3, hp)
            packet[0x13AD0:0x13AD2] = bytes((0, 5))
            packet[0x16E21], packet[0x17121] = shape, 0x3B
            packet[0x1141B] = 1  # Inactive upper bar can retain its layer.
            struct.pack_into(">HhI", packet, 0xF902, 0x0201, 151, 0x816E1C)
            queue = {bytes(packet[0x16E1C:0x16E26]): 0}
            rows = [(100, 100, 80, 80, 12, 0, (shape & 0x7F) << 16)]
            for visible in (True, False):
                player = dict(xywh=[162, 165, 88, 90], character_id=9, open_panel=False, gauge_full=0)
                s = state._scene(bytes(packet), rows, {1: player}, queue if visible else {}, [])
                self.assertEqual(s["observed_boss_panel"], dict(
                    name="徐晃", panel="lower", hp_pixels=hp, hp_width=1056, slot=1 if visible else None))
                self.assertIsNone(s["boss"])
                self.assertIsNone(s["second_boss"])
                self.assertEqual([(e["slot"], e["is_boss"]) for e in s["enemies"]],
                                 [(1, False)] if visible else [])

    def test_xu_huang_third_row_rejects_invalid_panel_or_party(self):
        packet = self.panel(2, 3, 762)
        packet[0x13AD0:0x13AD2] = bytes((0, 5))
        packet[0x16E21], packet[0x17121] = 0x39, 0x3B
        self.assertIsNotNone(state._observed_boss_panel(packet, 5, 0))
        for offset, value in ((0x13DDA, 0), (0x13DDA+0x406, 112), (0x13DDA+0x80C, 112),
                              (0x13DDA+0xC12, 112),
                              (0x13DC9, 1), (0x13DC9, 3), (0x16E21, 0x29), (0x17121, 0x2B),
                              (0x11082, 0), (0x17100, 0), (0x1124C, 2), (0x1124D, 2),
                              (0x11250, 2), (0x1141A, 3), (0x11084, 10), (0x1108B, 0x40)):
            with self.subTest(offset=offset):
                other = packet.copy()
                other[offset] = value
                self.assertIsNone(state._observed_boss_panel(other, 5, 0))
        for hp in (704, 1057):
            other = self.panel(2, 3, hp)
            other[0x13AD0:0x13AD2] = bytes((0, 5))
            other[0x16E21], other[0x17121] = 0x39, 0x3B
            self.assertIsNone(state._observed_boss_panel(other, 5, 0))
        regular = self.panel(2, 2, 699)
        regular[0x13AD0:0x13AD2] = bytes((0, 5))
        regular[0x16E21], regular[0x17121] = 0x39, 0x3B
        self.assertIsNone(state._observed_boss_panel(regular, 5, 0))
        self.assertEqual(state._boss(regular, 5)["hp_pixels"], 699)
        self.assertIsNone(state._observed_boss_panel(packet, 5, 1))
        self.assertIsNone(state._observed_boss_panel(packet, 6, 0))

    def test_xu_huang_pursuit_is_not_tied_to_the_clock(self):
        for section, layer, hp, shape, clock in ((2, 2, 528, 0x3A, 95), (2, 2, 478, 0x39, 38),
                                                 (2, 2, 578, 0x39, 97), (3, 1, 124, 0x3A, 52)):
            packet = self.panel(section, layer, hp)
            packet[0x13AD0], packet[0x13B16] = 0, clock
            packet[0x16E21], packet[0x17121] = shape, 0x3B
            self.assertEqual(state._boss(packet, 5), dict(name="徐晃", hp_pixels=hp,
                                                         hp_width=1056, slot=None))
            for offset, value in ((0x13DDA, 0), (0x13DDA + 0x406, 112), (0x13DC9, 4),
                                  (0x13AD0, 1), (0x16E21, 0x29), (0x17121, 0x2B),
                                  (0x11082, 0), (0x17100, 0), (0x11084, 99)):
                negative = packet.copy()
                negative[offset] = value
                self.assertIsNone(state._boss(negative, 5))

    def test_solo_xiahou_yuan_and_cheng_yu_extended_sections(self):
        for phase, section, layer, hp, body, shadow, name in (
                (8, 5, 2, 704, 0x28, 0x28, "夏侯渊"),
                (8, 6, 2, 550, 0x27, 0x28, "夏侯渊"),
                (4, 10, 2, 682, 0x24, 0x24, "程昱"),
                (4, 11, 2, 606, 0x23, 0x24, "程昱"),
                (4, 12, 1, 95, 0x24, 0x24, "程昱")):
            packet = self.panel(section, layer, hp)
            packet[0x13AD0], packet[0x1124C] = phase, 2
            packet[0x16E21], packet[0x17121] = body, shadow
            self.assertEqual(state._boss(packet, 5), dict(name=name, hp_pixels=hp,
                                                         hp_width=704, slot=None))
            for offset, value in ((0x13DDA, 0), (0x13DDA + 0x406, 112), (0x13DC9, 14),
                                  (0x16E21, 0x51), (0x17121, 0x51), (0x17100, 2),
                                  (0x11082, 0), (0x1124C, 3), (0x11084, 99)):
                negative = packet.copy()
                negative[offset] = value
                self.assertIsNone(state._boss(negative, 5))

    def test_solo_wei_last_wave_requires_a_live_final_lower_row(self):
        for phase, section, hp, body, shadow, name in (
                (8, 10, 315, 0x27, 0x28, "夏侯渊"), (4, 13, 329, 0x24, 0x24, "程昱")):
            for layer, blood in ((1, hp), (1, 0), (2, hp+352)):
                packet = self.panel(section, layer, blood)
                packet[0x13AD0], packet[0x1124C] = phase, 2
                packet[0x16E21], packet[0x17121] = body, shadow
                if layer != 1 or not blood:
                    self.assertIsNone(state._boss(packet, 5))
                    continue
                self.assertEqual(state._boss(packet, 5), dict(name=name, hp_width=704,
                                                             hp_pixels=hp, slot=None))
                self.assertIsNone(state._boss(packet, 4))
                for offset, value in ((0x13DDA, 0), (0x13DDA + 0x406, 112), (0x13DC9, section+1),
                                      (0x16E21, 0x39), (0x17121, 0x37), (0x17100, 2),
                                      (0x11082, 0), (0x1124C, 3), (0x11084, 99),
                                      (0x11250, 2), (0x1141A, 3), (0x13AD0, 0)):
                    with self.subTest(name=name, offset=offset):
                        other = packet.copy()
                        other[offset] = value
                        self.assertIsNone(state._boss(other, 5))

    def test_solo_huarong_observation_never_promotes_a_combat_target(self):
        # With a real actor the hint can link a slot, but neither the old
        # panels nor the enemy classification should inherit that link.
        for section, layer, hp in ((14, 1, 201), (15, 3, 949), (15, 2, 547),
                                   (16, 2, 546), (16, 1, 178)):
            upper = section != 14
            name, heading, slot = ("曹操", "upper", 2) if upper else ("程昱", "lower", 1)
            packet = self.panel(section, 1, 0 if upper else hp)
            packet[0x13AD0:0x13AD2] = bytes((4, 5))
            packet[0x1124C] = 2
            packet[0x16E21], packet[0x17121] = 0x24, 0x24
            if upper:
                packet[0x11082], packet[0x11250] = 0, 2
                packet[0x16E85], packet[0x1712B] = 0x20, 0x21
                struct.pack_into(">BBH", packet, 0x1141A, 3, layer, hp)
                width = hp - (layer-1)*352
                origin = 0x90582C if layer == 2 else 0x90572C
                struct.pack_into(">I", packet, 0x11256, origin + width//8*4)
                packet[0x11252] = width % 8
            addr = 0x16E1C + (slot-1)*100
            struct.pack_into(">HhI", packet, 0xF902, 0x0201, 151, 0x800000+addr)
            rows = [(100, 100, 80, 80, 11+slot, 0, packet[addr+5] << 16)]
            queue = {bytes(packet[addr:addr+10]): 0}
            for visible in (True, False):
                player = dict(xywh=[162, 165, 88, 90], character_id=12, open_panel=False, gauge_full=0)
                s = state._scene(bytes(packet), rows, {1: player}, queue if visible else {}, [])
                self.assertEqual(s["observed_boss_panel"], dict(
                    name=name, panel=heading, hp_pixels=hp, hp_width=1056 if upper else 704,
                    slot=slot if visible else None))
                self.assertIsNone(s["boss"])
                self.assertIsNone(s["second_boss"])
                self.assertEqual([(e["slot"], e["is_boss"]) for e in s["enemies"]],
                                 [(slot, False)] if visible else [])
            invalid = [(0x13DDA, 0), (0x13DDA + 0x406, 112), (0x13DC9, 17), (0x17100, 2)]
            if upper:
                invalid.extend(((0x16E85, 0x59), (0x1712B, 0x20), (0x11082, 2), (0x1124F, 8),
                                (0x11250, 0), (0x1141A, 2), (0x1141B, 0), (0x11252, 9)))
            else:
                invalid.extend(((0x16E21, 0x59), (0x17121, 0x20), (0x11082, 0), (0x1124F, 0),
                                (0x11250, 2), (0x1141A, 3), (0x1124D, 2), (0x11084, 9)))
            if section == 15 and layer == 3:
                invalid.append((0x13DC9, 16))
            if section == 16 and layer == 1:
                invalid.append((0x13DC9, 15))
            for offset, value in invalid:
                with self.subTest(section=section, layer=layer, offset=offset):
                    other = packet.copy()
                    other[offset] = value
                    self.assertIsNone(state._observed_boss_panel(other, 5, 4))
            self.assertIsNone(state._observed_boss_panel(packet, 5, 8))
            self.assertIsNone(state._observed_boss_panel(packet, 6, 4))

    def test_solo_huarong_upper_handoff_and_late_cao_cao(self):
        for section, layer, hp, pose in ((12, 3, 1056, 0x20C311), (13, 2, 690, 0x1FAB59),
                                         (14, 1, 202, 0x20B479), (14, 1, 160, 0x21087A),
                                         (15, 1, 288, 0x1FE9B7), (15, 1, 238, 0x1F5516)):
            packet = self.panel(section, 1, 0)
            packet[0x13AD0], packet[0x1124C] = 4, 2
            packet[0x16E21], packet[0x17121] = 0x24, 0x24
            packet[0x11250], packet[0x1712B] = 2, 0x21
            packet[0x16E85:0x16E88] = pose.to_bytes(3, "big")
            struct.pack_into(">BBH", packet, 0x1141A, 3, layer, hp)
            width = hp - (layer - 1) * 352
            origin = 0x90582C if layer == 2 else 0x90572C
            struct.pack_into(">I", packet, 0x11256, origin + width // 8 * 4)
            packet[0x11252] = width % 8
            if section == 12:
                packet[0x17100] = 2
                self.assertEqual(state._boss(packet, 5)["hp_pixels"], 0)
                negative = packet.copy()
                negative[0x1124F] = negative[0x11084] = 1
                self.assertIsNone(state._boss(negative, 5))
            else:
                packet[0x11082] = 0
                self.assertIsNone(state._boss(packet, 5))
                negative = packet.copy()
                negative[0x13DDA + 0x406] = 112
                self.assertIsNone(state._second_boss(negative, 5, 4))
            self.assertEqual(state._second_boss(packet, 5, 4),
                             dict(name="曹操", hp_width=1056, hp_pixels=hp, slot=None))
            for offset, value in ((0x13DC9, 16), (0x16E85, 0x51), (0x1712B, 0x51),
                                  (0x17100, 0), (0x1141A, 2), (0x11250, 0), (0x11252, 99)):
                negative = packet.copy()
                negative[offset] = value
                self.assertIsNone(state._second_boss(negative, 5, 4))
            if section == 15:
                for offset, value in ((0x13DDA, 0), (0x11082, 2), (0x17100, 2),
                                      (0x1124C, 3), (0x1124D, 2), (0x1124F, 1)):
                    negative = packet.copy()
                    negative[offset] = value
                    self.assertIsNone(state._second_boss(negative, 5, 4))
                for row, raw, base in ((1, 0, 0x90572C), (2, 352+hp, 0x90582C)):
                    negative = packet.copy()
                    struct.pack_into(">BBH", negative, 0x1141A, 3, row, raw)
                    width = raw - (row-1)*352
                    struct.pack_into(">I", negative, 0x11256, base + width//8*4)
                    negative[0x11252] = width % 8
                    self.assertIsNone(state._second_boss(negative, 5, 4))
                self.assertIsNone(state._second_boss(packet, 5, 0))
                self.assertIsNone(state._second_boss(packet, 6, 8))
            packet[0x16E85:0x16E88] = bytes.fromhex("211111")
            self.assertIsNone(state._second_boss(packet, 5, 4))

    def test_solo_sun_quan_and_cao_cao_enter_with_two_bars_then_only_one(self):
        for section, sun, cao in ((7, 704, 704), (7, 344, 479), (8, 217, 369),
                                  (8, 0, 241), (9, 0, 68), (9, 0, 10)):
            packet = self.panel(section, 2 if sun > 352 else 1, sun)
            packet[0x13AD0], packet[0x1124C] = 8, 2
            packet[0x17100], packet[0x11250] = 2 if sun else 1, 2
            packet[0x11082] = 2 if sun else 0
            packet[0x16E85], packet[0x1712B] = (0x1B, 0x1F) if section == 8 else (0x19, 0x1E)
            packet[0x16EE9], packet[0x17135] = 0x1F, 0x21
            layer = 2 if cao > 352 else 1
            struct.pack_into(">BBH", packet, 0x1141A, 2, layer, cao)
            width = cao - (layer - 1) * 352
            origin = 0x90582C if layer == 2 else 0x90572C
            struct.pack_into(">I", packet, 0x11256, origin + width // 8 * 4)
            packet[0x11252] = width % 8
            self.assertEqual(state._second_boss(packet, 6, 8),
                             dict(name="曹操", hp_width=704, hp_pixels=cao, slot=None))
            if sun:
                self.assertEqual(state._boss(packet, 6),
                                 dict(name="孙权", hp_width=704, hp_pixels=sun, slot=None))
                for offset in (0x1712B, 0x16E85, 0x11084):
                    negative = packet.copy()
                    negative[offset] = 99
                    self.assertIsNone(state._boss(negative, 6))
            else:
                self.assertIsNone(state._boss(packet, 6))
                negative = packet.copy()
                negative[0x1124F] = 4
                self.assertIsNone(state._second_boss(negative, 6, 8))
            for offset in (0x17135, 0x16EE9, 0x11252, 0x17100, 0x11250):
                negative = packet.copy()
                negative[offset] = 99
                self.assertIsNone(state._second_boss(negative, 6, 8))
            if section == 7 or not sun:
                packet[0x13DDA + 0x406] = 112
                self.assertIsNone(state._boss(packet, 6))
                self.assertIsNone(state._second_boss(packet, 6, 8))

    def test_late_final_pair_ties_each_pose_to_its_own_drawn_bar(self):
        for section, sun, cao in ((11, 704, 704), (11, 212, 401), (12, 591, 689), (12, 191, 145),
                                  (13, 129, 296), (13, 129, 274)):
            packet = self.panel(section, 2 if sun > 352 else 1, sun)
            packet[0x13AD0], packet[0x1124C] = 8, 2
            packet[0x17100] = packet[0x11250] = 2
            packet[0x13B16], packet[0x13B17] = 92, 100
            # Slot one is a leftover crane. Its shadow is unrelated.
            packet[0x16E21], packet[0x17121] = 0x44, 0x45
            packet[0x16E85], packet[0x1712B] = 0x1A, 0x1E
            packet[0x16EE9], packet[0x17135] = 0x1F, 0x21
            layer = 2 if cao > 352 else 1
            struct.pack_into(">BBH", packet, 0x1141A, 2, layer, cao)
            width = cao - (layer-1)*352
            origin = 0x90582C if layer == 2 else 0x90572C
            struct.pack_into(">I", packet, 0x11256, origin + width//8*4)
            packet[0x11252] = width % 8
            self.assertEqual(state._boss(packet, 6),
                             dict(name="孙权", slot=None, hp_width=704, hp_pixels=sun))
            self.assertEqual(state._second_boss(packet, 6, 8),
                             dict(name="曹操", slot=None, hp_width=704, hp_pixels=cao))
            for off, val in ((0x17100, 1), (0x11082, 0), (0x11250, 0), (0x13DDA, 0),
                             (0x13DDA+0x406, 1), (0x13B16, 1), (0x13B17, 30),
                             (0x1124C, 1), (0x1141A, 1), (0x11084, 9), (0x11252, 9),
                             (0x16E85, 0x44), (0x1712B, 0x45), (0x16EE9, 0x19), (0x17135, 0x45)):
                negative = packet.copy()
                negative[off] = val
                self.assertIsNone(state._boss(negative, 6), (off, section))
                self.assertIsNone(state._second_boss(negative, 6, 8), (off, section))
            if section == 12 and max(sun, cao) > 352:
                packet[0x13DC9] = 13
                self.assertIsNone(state._boss(packet, 6))
                self.assertIsNone(state._second_boss(packet, 6, 8))
            if section == 12 and max(sun, cao) <= 352:
                packet[0x13DC9] = 11
                self.assertIsNone(state._boss(packet, 6))
                self.assertIsNone(state._second_boss(packet, 6, 8))

    def test_solo_zuo_ci_needs_the_second_sprite_after_the_woodman(self):
        for section, hp, pose in ((4, 704, 0x44), (4, 509, 0x45),
                                  (5, 704, 0x44), (5, 678, 0x45), (5, 561, 0x45),
                                  (8, 373, 0x45)):
            packet = self.panel(section, 2, hp)
            packet[0x13AD0], packet[0x1124C] = 2, 2
            packet[0x16E85], packet[0x1712B] = pose, 0x45
            self.assertEqual(state._boss(packet, 6), dict(name="左慈", hp_width=704,
                                                         hp_pixels=hp, slot=None))
            if section == 4:
                upper = packet.copy()
                upper[0x1141A] = 1
                self.assertIsNone(state._boss(upper, 6))
            for offset, value in ((0x13DDA, 0), (0x13DDA + 0x406, 112), (0x13DC9, 3),
                                  (0x13DC9, 9),
                                  (0x16E85, 0x51), (0x1712B, 0x51), (0x17100, 2),
                                  (0x11082, 0), (0x11250, 2), (0x11084, 99)):
                negative = packet.copy()
                negative[offset] = value
                self.assertIsNone(state._boss(negative, 6))

    def test_solo_crane_on_first_strip_in_ninth_section_needs_live_timer(self):
        packet = self.panel(9, 2, 529)
        packet[0x13AD0], packet[0x1124C] = 2, 2
        packet[0x16E85], packet[0x1712B] = 0x44, 0x45
        packet[0x13B16], packet[0x13B17] = 88, 100
        self.assertEqual(state._boss(packet, 6), dict(name="左慈", hp_width=704,
                                                     hp_pixels=529, slot=None))
        for offset, value in ((0x13DDA, 0), (0x13DDA+0x406, 112), (0x13DC9, 10),
                              (0x16E85, 0x51), (0x1712B, 0x51), (0x17100, 2),
                              (0x11082, 0), (0x11250, 2), (0x11084, 99),
                              (0x1141A, 1), (0x13B16, 1), (0x13B16, 101), (0x13B17, 80)):
            negative = packet.copy()
            negative[offset] = value
            self.assertIsNone(state._boss(negative, 6))

    def test_meng_you_solo_poses_require_the_lower_panel(self):
        for section, hp, body, shadow in ((1, 634, 0x40, 0x42), (1, 546, 0x42, 0x43),
                                          (1, 374, 0x3E, 0x43), (2, 188, 0x41, 0x42),
                                          (2, 54, 0x3F, 0x43), (3, 450, 0x42, 0x43)):
            packet = self.panel(section, 1 if hp <= 352 else 2, hp)
            packet[0x13AD0], packet[0x1124C] = 0, 2
            packet[0x16E21], packet[0x17121] = body, shadow
            self.assertEqual(state._boss(packet, 6), dict(name="孟优", hp_width=704,
                                                         hp_pixels=hp, slot=None))
            if (body, shadow) == (0x41, 0x42):
                negative = packet.copy()
                negative[0x13DC9] = 1
                self.assertIsNone(state._boss(negative, 6))
            for offset, value in ((0x13DDA, 0), (0x13DDA + 0x406, 112), (0x13DC9, 4),
                                  (0x16E21, 0x51), (0x17121, 0x51), (0x17100, 2),
                                  (0x11082, 0), (0x11250, 2), (0x11084, 99)):
                negative = packet.copy()
                negative[offset] = value
                self.assertIsNone(state._boss(negative, 6))

    def test_gan_ning_late_count_two_requires_a_single_live_bar(self):
        for hp, shape in ((303, 0x33), (30, 0x32)):
            packet = self.panel(4, 1, hp)
            packet[0x13AD0] = 10
            packet[0x17100], packet[0x1124C] = 2, 2
            packet[0x16E21], packet[0x17121] = shape, 0x34
            self.assertEqual(state._boss(packet, 4), dict(name="甘宁", hp_pixels=hp,
                                                         hp_width=704, slot=None))
            for offset, value in ((0x13DDA, 0), (0x13DDA + 0x406, 112), (0x13DC9, 3),
                                  (0x13AD0, 9), (0x16E21, 0x29), (0x17121, 0x2B),
                                  (0x11082, 0), (0x11250, 2), (0x1141A, 1),
                                  (0x1124C, 3), (0x1124D, 2), (0x11084, 99)):
                negative = packet.copy()
                negative[offset] = value
                self.assertIsNone(state._boss(negative, 4))


class SoloWeaponTest(unittest.TestCase):
    observed = (
        (6, 0x387840, 0x387880, "0x024E", "0x024F"),
        (15, 0x38B480, 0x38B4C0, "0x024E", "0x024F"),
        (7, 0x387A40, 0x387A80, "0x0251", "0x0253"),
        (16, 0x38B500, 0x38B540, "0x0251", "0x0253"),
        (3, 0x386C80, 0x386D00, "0x0244", "0x0246"),
        (12, 0x38B140, 0x38B1C0, "0x0244", "0x0246"),
    )

    def test_one_player_tags_do_not_transfer_to_another_owner(self):
        for char, basic, swap, old, new in self.observed:
            for tag, hand, spare in ((basic, old, new), (swap, new, old)):
                packet = bytearray(0x20000)
                struct.pack_into(">IIHH", packet, 0xDB86, tag, 0xA00000, 2, 0x200)
                packet[0x11534] = 1
                row = [dict(id=spare, count=1)]
                self.assertEqual(state._weapon_id_hint(packet, 0, char, row, {}, []), hand)
                row[0]["id"] = hand
                self.assertIsNone(state._weapon_id_hint(packet, 0, char, row, {}, []))
                row[0]["id"] = spare
                packet[0xDB91] = 1
                self.assertIsNone(state._weapon_id_hint(packet, 0, char, row, {}, []))

    @staticmethod
    def available(char=6, old="0x024E", new="0x024F"):
        s, c, m = sample(char, 4)
        s["pause_combat"] = False
        s["players"][1].update(
            inventory_slot_count=1, item_candidates=[dict(id=new, slot=1, count=1)],
            selected_slot=1, hud_item_id=new, hud_item_count=1, panel_closed=True,
            weapon_id_hint=old)
        return s, c, m

    def test_bound_and_clear_before_discarding_anything(self):
        for char, basic, swap, old, new in self.observed:
            s, c, m = self.available(char, old, new)
            q = route.Xinye(weapon_goal=new)
            pressed = []
            for f in range(49):
                if f == 11:
                    p = s["players"][1]
                    p["weapon_id_hint"], p["hud_item_id"] = new, old
                    p["item_candidates"][0]["id"] = old
                v = q.decide(f, s, c, m)
                if v and v[0]:
                    pressed.append(v[0])
            self.assertEqual(pressed, [D] if char == 12 else [D, B | C])

    def test_timeout_no_second_d_or_discard_on_unconfirmed_hand(self):
        s, c, m = self.available()
        q = route.Xinye()
        keys = [q.decide(f, s, c, m) for f in range(125)]
        self.assertEqual([v[0] for v in keys if v and v[0]], [D])

    def test_wait_for_switch_animation_and_abort_discard_if_threat_returns(self):
        for interrupted in (False, True):
            s, c, m = self.available()
            p = s["players"][1]
            change = route.Exchange()
            pressed = []
            for f in range(45):
                if f == 11:
                    p.update(weapon_id_hint="0x024F", hud_item_id="0x024E")
                    p["item_candidates"][0]["id"] = "0x024E"
                    m[36]["mode"] = 6
                if f == 32:
                    m[36]["mode"] = 2
                    if interrupted:
                        s["edge_attacks"] = [dict(slot=1)]
                result = change.decide(f, s, c, m)
                if result and result[0]:
                    pressed.append((f, result[0]))
            self.assertEqual([key for _, key in pressed], [D] if interrupted else [D, B | C])
            if not interrupted:
                self.assertEqual(change.dropped, 32)
                self.assertIsNone(change.discarded)

    def test_new_threat_or_uncertain_initial_weapon_prevents_change(self):
        s, c, m = self.available()
        for danger in (True, False):
            q = route.Xinye()
            if danger:
                s["edge_attacks"] = [dict(slot=1)]
            else:
                s["edge_attacks"] = []
                s["players"][1]["weapon_id_hint"] = None
            self.assertTrue(all(q.decide(f, s, c, m) is None for f in range(70)))


if __name__ == "__main__":
    unittest.main()
