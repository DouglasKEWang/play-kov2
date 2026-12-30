"""Offline regressions from a shield pincer and a low hopping cut at the river edge."""
import unittest
if __package__:
    from . import live_baihe_hop as hop
    from .pgm import A, B, C, DOWN, LEFT, RIGHT, UP
else:
    import live_baihe_hop as hop
    from pgm import A, B, C, DOWN, LEFT, RIGHT, UP


def body(x, y, z=0, mode=2):
    return dict(world_x=x, world_y=y, vertical_offset=z, mode=mode)


class River(unittest.TestCase):
    def setUp(self):
        self.state = dict(chapter=2, phase_byte=2, section_signal=3,
                          players={1: {}, 2: {}}, enemies=[])
        self.motion = {36: body(200, 180), 37: body(210, 182)}
        self.combat = {36: dict(role=5, form=5, hp=12), 37: dict(role=13, form=13, hp=10)}

    def shields(self, pads=(A, DOWN), responding=()):
        return hop.crossed_leap(self.state, self.combat, self.motion, self.state["players"],
                                self.bodies, responding, pads)

    def prepare(self):
        self.combat[29] = self.combat[31] = dict(role=59, hp=55)
        self.motion[29] = body(100, 181, -22, 3)
        self.motion[31] = body(360, 174, -48, 1)
        self.bodies = [(2, 59, self.motion[29], 0x4E189B, False)]

    def test_cancel_the_launch_only_at_a_confirmed_pincer(self):
        self.prepare()
        self.assertEqual(self.shields(), (LEFT | C, LEFT | C))
        self.assertEqual(self.shields((B, DOWN), {2}), (B, DOWN))
        self.combat[37]["hp"] = 40
        self.assertEqual(self.shields(), (LEFT | C, DOWN))
        self.motion[31]["world_x"] = 125
        self.assertEqual(self.shields(), (A, DOWN))

    def test_wrong_way_jump_and_open_panels_do_not_trigger(self):
        self.prepare()
        self.bodies = [(2, 59, self.motion[29], 0x4E189B, True)]
        self.assertEqual(self.shields(), (A, DOWN))
        self.prepare()
        self.state["players"][2]["open_panel"] = True
        self.assertEqual(self.shields(), (A, DOWN))

    def jump(self, visible, positions, pads=(0, 0)):
        self.state["section_signal"] = 5
        self.state["enemies"] = [dict(slot=1, shape=0x25CDAB)] if visible else []
        self.combat[28] = dict(role=26, hp=200)
        guard = hop.LowHop()
        for f, (x, y, z) in enumerate(positions):
            self.motion[28] = body(x, y, z, 3)
            yield guard.poll(f, self.state, self.combat, self.motion, pads)

    def test_one_visible_jump_no_block_at_windup_or_rise(self):
        rise = [0]*6 + [-6, -12, -20, -29, -38, -46, -53, -57]
        drop = [-56, -54, -51, -47, -42, -37, -30, -23]
        self.state["players"][2] = dict(position_valid=False, center_x=None, lane_y=None)
        steps = list(self.jump(True, [(160, 182, z) for z in rise+drop]))
        self.assertEqual(set(steps[:-1]), {(0, 0)})
        self.assertEqual(steps[-1], (LEFT | C, LEFT | C))

    def test_clipped_descent_requires_the_short_arc_and_preserves_special_keys(self):
        arc = [-20, -29, -38, -46, -53, -57, -56, -54, -51, -47, -42, -37]
        steps = list(self.jump(False, [(81, 200, z) for z in arc], (RIGHT, B)))
        self.assertEqual(steps[-1], (UP, B))
        wrong = [-95, -90, -83, -76, -69, -62, -55, -48, -41, -34, -28, -22]
        self.assertEqual(set(self.jump(False, [(81, 200, z) for z in wrong])), {(0, 0)})
        # A fragment of the descent from a higher attack is not a low hop.
        fragment = [-57, -54, -51, -47, -42, -37, -31, -24]
        self.assertEqual(set(self.jump(False, [(81, 200, z) for z in fragment])), {(0, 0)})
        self.state["chapter"] = 3
        self.assertEqual(set(self.jump(False, [(81, 200, z) for z in arc])), {(0, 0)})

    def test_other_defenses_have_priority_and_the_next_wave_needs_a_new_cue(self):
        self.state["section_signal"] = 5
        self.state["enemies"] = [dict(slot=1, shape=0x25CDAB)]
        self.combat[28] = dict(role=26, hp=200)
        guard = hop.LowHop()
        arc = [-20, -29, -38, -46, -53, -57, -56, -54, -51, -47, -42, -37, -31, -23]
        for f, z in enumerate(arc):
            self.motion[28] = body(160, 180, z, 3)
            result = guard.poll(f, self.state, self.combat, self.motion, (0, UP), {2})
        self.assertEqual(result, (LEFT | C, UP))
        self.motion[28] = body(160, 180, 0, 2)
        self.assertEqual(guard.poll(f+1, self.state, self.combat, self.motion, (0, UP)), (0, UP))
        self.motion[28] = body(160, 180, -20, 3)
        self.assertEqual(guard.poll(f+2, self.state, self.combat, self.motion, (0, UP)), (0, UP))

    def test_finish_with_own_skill_only_after_a_confirmed_dam_fight(self):
        target = dict(slot=1, is_boss=True)
        self.combat[28] = dict(role=26, hp=7)
        self.motion[28] = body(250, 184, mode=8)
        def choose():
            return hop.finishing_line(self.state, self.combat, self.motion, 1, target)
        self.assertIsNone(choose())
        self.state["section_signal"] = 6
        self.assertEqual(choose(), RIGHT)
        self.motion[28]["vertical_offset"] = -62
        self.assertEqual(choose(), 0)
        self.motion[28]["vertical_offset"] = 0
        self.combat[28]["hp"] = 1
        self.assertIsNone(choose())
        self.combat[28].update(role=32, hp=8)
        self.assertIsNone(choose())
        self.combat[28]["role"] = 26
        self.combat[37]["hp"] = 80
        self.assertIsNone(choose())
        self.combat[37]["hp"] = 10
        self.state["prompt"] = "surrender"
        self.assertIsNone(choose())

    def exposed(self):
        self.state.update(section_signal=5, dam={"stage": 3})
        self.combat[28] = dict(role=26, hp=230)
        self.combat[36]["hp"], self.combat[37]["hp"] = 3, 2
        self.motion[28] = body(175, 191)
        self.guard, self.wait = hop.LowHop(), {}

    def follow(self, f, keys, protected=()):
        return self.guard.follow(f, self.state, self.combat, self.motion, keys, protected, self.wait)

    def test_no_off_line_jab_only_after_a_guard_and_broken_gate(self):
        self.exposed()
        keys = LEFT, A
        self.assertEqual(self.follow(44, keys), keys)
        self.guard.hold[2] = 28, 3, 38, LEFT | C
        self.assertEqual(self.follow(44, keys), (LEFT, 0))
        self.assertEqual(self.follow(44, keys, {2}), keys)
        self.assertEqual(self.follow(80, keys), keys)
        self.assertEqual(self.follow(44, (LEFT, A | B)), (LEFT, A | B))
        self.state["dam"]["stage"] = 2
        self.assertEqual(self.follow(44, keys), keys)
        self.state.pop("dam")
        self.assertEqual(self.follow(44, keys), keys)
        self.state["dam"] = {"stage": 3}
        self.combat[37]["hp"] = 20
        self.assertEqual(self.follow(44, keys), keys)
        self.combat[37]["hp"] = 2
        self.motion[28]["world_y"] = 182
        self.assertEqual(self.follow(44, keys), keys)

    def test_cover_teammate_after_recovery_requires_same_side_and_current_guard(self):
        self.exposed()
        keys = 0, LEFT | C
        self.motion[28] = body(175, 184, -23, 3)
        self.assertEqual(self.follow(44, keys), keys)
        self.guard.hold[2] = 28, 42, 77, LEFT | C
        self.assertEqual(self.follow(44, keys), (LEFT | C, LEFT | C))
        self.assertEqual(self.follow(44, (0, UP)), (0, UP))
        self.assertEqual(self.follow(44, keys, {1}), keys)
        self.assertEqual(self.follow(57, keys), keys)
        self.motion[36]["world_x"] = 149
        self.assertEqual(self.follow(44, keys), keys)

    def test_incoming_jump_from_clipped_spearman_blocks_then_delays_gold(self):
        self.exposed()
        keys = 0, UP
        self.state["section_signal"] = 6
        self.combat[29] = dict(role=50, hp=23)
        del self.guard.spears  # resume from a pre-extension snapshot
        self.motion[29] = body(32, 180, -40, 3)
        self.assertEqual(self.follow(3, keys), keys)
        self.motion[29]["world_x"] = 29  # flying away
        self.assertEqual(self.follow(4, keys), keys)
        self.motion[29]["world_x"] = 32
        self.wait[1, hop.GOLD] = 100
        self.assertEqual(self.follow(5, keys), (LEFT | C, LEFT | C))
        self.assertEqual(self.wait, {(1, hop.GOLD): 100, (2, hop.GOLD): 37})
        self.motion[29]["world_x"] = 35
        self.assertEqual(self.follow(7, keys), keys)  # stale observation
        self.motion[29]["world_x"] = 38
        self.motion[29]["vertical_offset"] = 0
        self.assertEqual(self.follow(8, keys), keys)

    def test_ordinary_walking_and_healthy_players_keep_their_pads(self):
        arc = [-20, -29, -38, -46, -53, -57, -56, -54, -51, -47, -42, -37, -31, -23]
        self.combat[36]["hp"] = self.combat[37]["hp"] = 80
        self.assertEqual(set(self.jump(True, [(100, 186, z) for z in arc])), {(0, 0)})
        self.combat[36]["hp"] = self.combat[37]["hp"] = 12
        steps = self.jump(True, [(100, 186, z) for z in arc], (DOWN, UP))
        for _ in arc:
            self.motion[36]["world_y"] += 1
            self.motion[37]["world_y"] -= 1
            self.assertEqual(next(steps), (DOWN, UP))


if __name__ == "__main__":
    unittest.main()
