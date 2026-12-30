"""Exercise the live policies with synthetic observations. No game files required."""
import unittest

if __package__:
    from . import live_chain as chain, live_squad, live_field, live_moves, reactions
    from .pgm import A, B, C, DOWN, LEFT, RIGHT, UP
else:
    import live_chain as chain
    import live_squad
    import live_field
    import live_moves
    import reactions
    from pgm import A, B, C, DOWN, LEFT, RIGHT, UP


def foot(x, y=160, mode=2, z=0):
    return dict(world_x=x, world_y=y, mode=mode, vertical_offset=z, attack_group=0)


def scene(role=13, seat=1, gap=57, target=45):
    p = dict(character_id=reactions.PLAYER_ROLES.index(role), position_valid=True,
             hp_pixels=80, center_x=170, lane_y=160, gauge_full=0, item_candidates=[],
             sprite_index=0, lives_with_current=2, weapon_id_hint="0x0242" if role == 13 else "0x0251")
    e = dict(slot=1, center_x=170+gap, lane_y=160, xywh=[136+gap, 95, 68, 65],
             shape=123, sprite_index=1, is_boss=False)
    s = dict(players={seat: p}, enemies=[e], chapter_signal=1, chapter=1, phase_byte=0,
             section_signal=0, camera=dict(x=0, y=0), drops=[], boss=None,
             sprites=[[130, 96, 80, 64, 7, 0, 2], [136+gap, 95, 68, 65, 7, 1, 123]])
    c = {35+seat: dict(role=role, form=role, hp=80), 28: dict(role=target, form=target, hp=352)}
    m = {35+seat: foot(170), 28: foot(170+gap)}
    return s, c, m, p, e


class Contact(unittest.TestCase):
    def start(self, role=13, seat=1, gap=57, goal="auto"):
        self.seat = seat
        self.s, self.c, self.m, self.p, self.e = scene(role, seat, gap)
        self.ai = chain.Chains(goal)
        self.f = -1

    def tick(self, **options):
        self.f += 1
        self.ai.begin(self.f, self.s)
        result = self.ai.engage(self.s, self.c, self.m, self.seat, self.e, **options)
        if result:
            self.ai.finish([0]*(self.seat-1)+[result[0]])
        return result

    def confirm(self):
        self.assertEqual(self.tick()[0], A)
        self.m[self.seat+35]["mode"] = 3
        for _ in range(6):
            self.tick()
        self.c[28]["hp"] -= 9
        self.m[28]["mode"] = 8
        self.tick()
        self.assertEqual(self.ai.events[-1]["event"], "命中")
        self.assertEqual(self.ai.events[-1]["damage"], 9)

    def test_independent_seats_and_roles(self):
        for role in (13, 8):
            for seat in range(1, 5):
                with self.subTest(role=role, seat=seat):
                    self.start(role, seat)
                    self.confirm()
                    self.assertEqual(set(self.ai.active), {seat})
                    self.assertEqual([self.tick()[0] for _ in range(3)], [0, 0, A])

    def test_early_launcher_still_needs_three_confirmed_ground_contacts(self):
        self.start(seat=2)
        self.confirm()
        for _ in range(2):
            for _ in range(8):
                self.tick(early_launch=True)
            self.c[28]["hp"] -= 5
            self.tick(early_launch=True)
        self.assertEqual([self.tick(early_launch=True)[0] for _ in range(3)], [0, 0, DOWN])
        self.assertEqual(self.ai.active[2].move, chain.LAUNCH)

    def test_fly_needs_third_confirmed_contact(self):
        for goal, expected in (("damage", A), ("score", RIGHT | A)):
            self.start(goal=goal)
            self.confirm()
            for _ in range(2):
                for _ in range(8):
                    self.tick()
                self.c[28]["hp"] -= 4
                self.tick()
            self.assertEqual([self.tick()[0] for _ in range(3)], [0, 0, expected])

    def test_final_hit_before_the_target_list_drops_the_slot(self):
        for seat in range(1, 5):
            self.start(seat=seat)
            self.c[28]["hp"] = 6
            self.tick()
            self.m[35+seat]["mode"] = 3
            for _ in range(9):
                self.tick()
            self.s["enemies"].clear()
            self.c[28]["hp"] = 0
            self.m[28]["mode"] = 8
            self.ai.begin(self.f+1, self.s, self.c, self.m)
            last, = self.ai.events
            self.assertTrue(last["terminal"])
            self.assertEqual((last["seat"], last["damage"], last["hp"]), (seat, 6, 0))
            self.ai.finish((0,) * seat)
            self.assertFalse(self.ai.active)
            self.assertEqual(self.ai.events, [last])

    def test_terminal_requires_a_non_contested_and_current_attack(self):
        for case in ("early", "ally", "reset", "other", "swap", "menu", "far", "gap"):
            self.start()
            self.c[28]["hp"] = 9
            self.tick()
            for _ in range(0 if case == "early" else 8):
                self.tick()
            self.c[28]["hp"] = 0
            self.s["enemies"].clear()
            self.m[36]["mode"] = 3
            self.m[28]["mode"] = 8
            if case == "ally":
                self.m[37], self.c[37] = foot(205, mode=3), self.c[36].copy()
            elif case == "reset":
                self.m[28]["mode"] = 1
            elif case == "other":
                self.c[28].update(role=53, form=53)
            elif case == "swap":
                self.p["weapon_id_hint"] = "0x0243"
            elif case == "menu":
                self.p["open_panel"] = "items"
            elif case == "far":
                self.m[28]["world_x"] += 150
            self.ai.begin(self.f + (2 if case == "gap" else 1), self.s, self.c, self.m)
            self.assertNotIn("命中", [e["event"] for e in self.ai.events], case)

    def test_another_seats_hit_is_not_ours(self):
        self.start()
        self.tick()
        self.m[36]["mode"] = 3
        for _ in range(7):
            self.tick()
        self.c[39] = dict(hp=80, role=8, form=8)
        self.m[39] = foot(230, mode=3)
        self.m[28]["mode"] = 8
        self.c[28]["hp"] -= 5
        self.assertEqual(self.tick(), (0, "归属不明"))
        self.assertFalse(self.ai.active)

    def test_damage_before_startup_and_hit_labels_do_not_confirm(self):
        self.start()
        self.tick()
        self.c[28]["hp"] -= 6
        self.m[28]["mode"], self.m[36]["mode"] = 8, 3
        self.assertEqual(self.tick()[0], 0)
        self.assertFalse(self.ai.active)
        self.start()
        self.s["hit_labels"] = [{"value": 199}]
        self.tick()
        self.m[36]["mode"] = 3
        self.p["score"] = 80000
        pads = [self.tick()[0] for _ in range(34)]
        self.assertFalse(any(pads[2:]))
        self.assertFalse(self.ai.active)

    def test_new_target_or_gear_never_inherits_a_chain(self):
        for changed in ("target", "weapon", "hurt", "healed", "lane", "swap", "pause", "missing"):
            self.start()
            self.confirm()
            if changed == "target":
                self.c[28]["role"] = 44
            elif changed == "weapon":
                self.p["weapon_id_hint"] = None
            elif changed == "hurt":
                self.c[36]["hp"] -= 1
            elif changed == "healed":
                self.c[28]["hp"] += 1
            elif changed == "lane":
                self.m[28]["world_y"] += 32
            elif changed == "swap":
                self.m[28]["world_x"] = 125
            elif changed == "pause":
                self.s["pause_combat"] = True
            else:
                self.s["enemies"] = []
            self.assertEqual(self.tick()[0], 0, changed)
            self.assertFalse(self.ai.active, changed)

    def test_preemption_gap_room(self):
        self.start()
        self.tick()
        self.ai.finish((LEFT | C,))
        self.assertFalse(self.ai.active)
        self.tick()
        self.ai.begin(5, self.s)
        self.assertFalse(self.ai.active)
        self.f = 5
        self.tick()
        self.s["phase_byte"] = 6
        self.ai.begin(7, self.s)
        self.assertFalse(self.ai.active)

    def test_prone_thrust_and_mirror(self):
        for side, sign in ((LEFT, -1), (RIGHT, 1)):
            self.start(gap=112*sign)
            self.s["sprites"][0][5] = int(sign < 0)
            self.m[28]["mode"] = 8
            self.e["xywh"][3] = 41
            self.assertEqual([self.tick()[0] for _ in range(9)],
                             [DOWN]*3+[DOWN | side]*3+[side | A]*3)
            self.ai.cancel(1, "接管")
            self.assertEqual(self.tick()[0], 0)
            self.assertFalse(self.ai.active)

    def test_no_thrust_with_unknown_gear_or_ordinary_zhao(self):
        for role in (13, 2):
            self.start(role=role, gap=83)
            self.m[28]["mode"] = 8
            self.e["xywh"][3] = 41
            self.p["weapon_id_hint"] = None
            self.assertEqual(self.tick(), (0, "等起身"))

    def test_pang_changes_move_with_distance(self):
        self.start(8, gap=92)
        self.assertEqual([self.tick()[0] for _ in range(8)], [DOWN]*4+[UP | A]*4)
        self.start(8, gap=56)
        self.assertEqual(self.tick()[0], A)

    def test_delayed_spike_confirm_then_update_both_axes(self):
        self.start(8, seat=4, gap=92)
        self.tick()
        self.m[39]["mode"] = 6
        for _ in range(40):
            self.tick()
        self.c[28]["hp"] -= 28
        self.m[28].update(mode=8, vertical_offset=-100, world_x=305, world_y=145)
        self.tick()
        self.m[39]["mode"] = 2
        self.assertEqual(self.tick()[0], RIGHT | UP)
        self.m[28].update(world_y=160)
        self.assertEqual(self.tick()[0], RIGHT)
        self.m[28].update(world_x=268)
        self.assertEqual(self.tick()[0], 0)  # still just one confirmed hit
        self.c[28]["hp"] -= 28
        self.assertEqual(self.tick()[0], DOWN)
        self.assertEqual(self.ai.active[4].hits, 2)
        self.assertEqual(self.ai.active[4].spikes, 2)
        self.c[28].update(role=35, form=35)
        self.assertEqual(self.tick()[0], 0)
        self.assertFalse(self.ai.active)

    def test_briefly_hidden_spike_target_must_still_have_a_live_motion_slot(self):
        self.start(8, gap=92)
        self.tick()
        self.m[36]["mode"] = 6
        for _ in range(40):
            self.tick()
        self.c[28]["hp"] -= 28
        self.m[28].update(mode=8, vertical_offset=-160)
        self.tick()
        self.s["enemies"].clear()
        self.ai.begin(self.f+1, self.s)
        self.assertEqual(self.ai.obscured(1, self.s, self.c, self.m, [])[0], 0)
        self.assertIn(1, self.ai.active)
        self.ai.begin(self.f+2, self.s)
        self.c[28]["hp"] = 0
        self.assertEqual(self.ai.obscured(1, self.s, self.c, self.m, [])[0], 0)
        self.assertFalse(self.ai.active)

    def test_distant_spike_requires_the_measured_enemy(self):
        self.start(8, gap=146)
        self.assertEqual(self.tick()[0], DOWN)
        self.start(8, gap=146)
        self.c[28].update(role=52, form=52)
        self.assertIsNone(self.tick())

    def test_pursuit_recomputes_both_axes(self):
        self.start(8)
        self.confirm()
        a = self.ai.active[1]
        a.taps = 3
        self.m[36]["mode"] = 2
        self.m[28].update(world_x=265, world_y=172)
        self.assertEqual(self.tick()[0], DOWN | RIGHT)
        self.m[28].update(world_y=147)
        self.assertEqual(self.tick()[0], UP | RIGHT)
        self.m[28].update(world_x=138)
        self.assertEqual(self.tick()[0], 0)
        self.assertFalse(self.ai.active)


class Party(unittest.TestCase):
    def test_third_seat_only_and_target_gone(self):
        s, c, m, p, e = scene(13, 3)
        ai = live_squad.Squad()
        self.assertEqual(ai.decide(100, s, c, m, (C, A, LEFT, RIGHT), seats=(3,)), (C, A, A, RIGHT))
        c[29], m[29] = c[28], m[28]
        s["enemies"] = [dict(e, slot=2)]
        self.assertEqual(ai.decide(101, s, c, m, (0, 0, LEFT), seats=(3,)), (0, 0, 0))
        self.assertFalse(ai.chains.active)
        self.assertEqual(ai.decide(102, s, c, m, (0, 0, LEFT), seats=(3,)), (0, 0, A))
        self.assertEqual(ai.decide(103, s, c, m, (0, 0, B), seats=()), (0, 0, B))

    def test_separate_opponents_and_one_owner_for_overlap(self):
        for overlap in (True, False):
            s, c, m, p, e = scene(13)
            s["players"][4] = dict(p, character_id=7, lane_y=160 if overlap else 110, weapon_id_hint="0x0251")
            s["enemies"].append(dict(e, slot=2, lane_y=160 if overlap else 110))
            c[39], c[29] = dict(role=8, form=8, hp=65), c[28]
            m[39], m[29] = foot(170, 160 if overlap else 110), foot(230, 160 if overlap else 110)
            out = live_squad.Squad().decide(10, s, c, m, (0,)*4)
            self.assertEqual(out.count(A), 1 if overlap else 2)

    def test_all_heroes_have_a_ground_opening(self):
        for r in reactions.PLAYER_ROLES:
            s, c, m, p, e = scene(r, gap=48)
            self.assertEqual(live_squad.Squad().decide(10, s, c, m, (0,)), (A,), r)

    def test_invalid_seat_and_role_mismatch(self):
        s, c, m, p, e = scene()
        for i in (-1, True, 5):
            with self.assertRaises(ValueError):
                live_squad.Squad().decide(1, s, c, m, (0, 0), seats=(i,))
        c[36]["role"] = 8
        self.assertEqual(live_squad.Squad().decide(1, s, c, m, (A,)), (0,))

    def test_short_inputs_release_and_mirror(self):
        for style in live_moves.STYLES.values():
            for cmd in (style.finish, style.boss, "6A"):
                for side in (LEFT, RIGHT):
                    pads = [live_moves.motion_key(cmd, side, j) for j in range(10)]
                    self.assertIsNone(pads[-1])
                    self.assertTrue(any((p or 0) & (B if cmd.endswith("B") else A) for p in pads))
                    self.assertFalse(any(p and p & LEFT and p & RIGHT for p in pads))


class Field(unittest.TestCase):
    def test_do_not_follow_a_dead_or_recycled_slot(self):
        for event in ("dead", "rise", "recycled", "gap", "timeout", "room"):
            s, c, m, p, e = scene(target=58)
            field = live_field.Field()
            field.observe(10, s, c, m)
            s["enemies"].clear()
            m[28]["world_x"] = 480
            p["center_x"] = 411
            field.observe(11, s, c, m)
            self.assertEqual(field.regroup(s, p)[0], LEFT)
            if event == "dead":
                c[28]["hp"] = 0
            elif event == "rise":
                c[28]["hp"] += 1
            elif event == "recycled":
                c[28]["role"] += 1
            elif event == "room":
                s["section_signal"] += 1
            for t in range(12, 127 if event == "timeout" else 13):
                field.observe(999 if event == "gap" else t, s, c, m)
            self.assertIsNone(field.regroup(s, p), event)

    def test_box_route_yields_to_nearby_threat_and_times_out(self):
        s, c, m, p, e = scene()
        s["chests"] = [dict(style="wood", world_x=207, world_y=160, position_valid=True)]
        field = live_field.Field()
        field.observe(1, s, c, m)
        self.assertFalse(field.chest(s, {1: p}, [e], m))
        self.assertEqual(field.chest(s, {1: p}, [], m)[1][0], A)
        m[36]["world_y"] -= 10
        self.assertEqual(field.chest(s, {1: p}, [], m)[1][0], DOWN)
        for t in range(2, 113):
            field.observe(t, s, c, m)
        self.assertFalse(field.chest(s, {1: p}, [], m))
        s["phase_byte"] = 6
        self.assertFalse(field.chest(s, {1: p}, [], m))
