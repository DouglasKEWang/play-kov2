"""Close-range fire should outlast the portrait, but never a lost target."""
import unittest

if __package__:
    from .live_deity import Summons
    from .solo_counsel import Counsel
    from .solo_zuoci import ZuoCi
    from .test_solo_redblade import sword
    from .pgm import A, B, LEFT, RIGHT
else:
    from live_deity import Summons
    from solo_counsel import Counsel
    from solo_zuoci import ZuoCi
    from test_solo_redblade import sword
    from pgm import A, B, LEFT, RIGHT


def pass_by(dx=-54):
    s, c, m, p = sword(dx, 5)
    s.update(section_signal=9, position_suspended=False)
    s["sprites"][0][5] = int(dx < 0)
    c[36].update(role=16, form=16)
    p.update(character_id=14)
    s["boss"]["hp_pixels"] = c[28]["hp"] = 223
    return s, c, m, p


class TestCraneFire(unittest.TestCase):
    def test_valid_both_sides_cost_one_then_jump_then_strike(self):
        for gap, first in ((-54, RIGHT), (61, LEFT)):
            s, c, m, p = pass_by(gap)
            ai = Summons()
            self.assertEqual(ZuoCi().decide(0, s, c, m, summons=ai)[0], first)
            keys = []
            for f in range(1, 155):
                if f == 17:
                    p.update(gauge_full=4, position_valid=False)
                    s.update(pause_combat=True, position_suspended=True)
                    s["boss"]["slot"] = None
                if f == 143:
                    m[36]["vertical_offset"] = -22
                answer = ai.tick(f, s, c, m, (1,))
                if answer is None:
                    break
                keys.append(answer[1][0])
            self.assertEqual(keys[16:136], [0]*120)
            self.assertEqual(keys[136:140], [B]*4)
            self.assertEqual(keys[140:148], [0]*8)
            self.assertEqual(keys[148:], [A]*3)
            self.assertIsNone(ai.active)

    def test_no_blind_start_during_mask_or_with_other_threat(self):
        for case in ('empty', 'role', 'near', 'masked', 'ally', 'extra', 'wrong', 'wide', 'talisman'):
            s, c, m, p = pass_by()
            if case == 'empty':
                p['gauge_full'] = None
            elif case == 'role':
                c[36]['role'] = 5
            elif case == 'near':
                m[28]['world_x'] = m[36]['world_x']-8
            elif case == 'masked':
                s['boss']['slot'] = None
                s.update(position_suspended=True, pause_combat=True)
            elif case == 'ally':
                s['players'][2] = {}
            elif case == 'extra':
                c[31] = dict(hp=30, role=65)
                m[31] = dict(m[36])
            elif case == 'wide':
                m[28]['world_y'] += 16
            elif case == 'talisman':
                s['sprites'].append((154, 92, 32, 19, 7, 0, 0x5E38F7))
            else:
                s['sprites'][0][5] = 0
            ai = Summons()
            self.assertIsNone(ZuoCi().decide(0, s, c, m, summons=ai), case)
            self.assertIsNone(ai.active, case)

    def test_keep_a_small_margin_at_the_edge_before_spending_a_bar(self):
        for x in (3, 4, 443, 444, 449):
            s, c, m, p = pass_by(48 if x >= 200 else -48)
            m[28]["world_x"] = x
            m[36]["world_x"] = x + (48 if x < 200 else -48)
            ai = Summons()
            self.assertEqual(bool(ai.crane(0, s, c, m, 28)), 4 <= x <= 443, x)

    def test_break_on_wrong_overlay_meter_target_landing_or_gap(self):
        for case in ("meter", "no_effect", "panel", "other", "shadow", "lost", "jump", "hurt", "frame"):
            s, c, m, p = pass_by()
            ai = Summons()
            self.assertTrue(ai.crane(0, s, c, m, 28))
            for f in range(1, 150):
                if f == 17:
                    p.update(gauge_full=5 if case == "meter" else 4, position_valid=False)
                    s.update(pause_combat=True, position_suspended=case != "no_effect")
                    s["boss"]["slot"] = None
                if f == 129:
                    if case == "panel":
                        s["boss"]["slot"] = 2
                    elif case == "other":
                        c[29] = dict(c[28])
                    elif case == "shadow":
                        c[28]['form'] = 45
                    elif case == "lost":
                        s['boss'] = None
                    elif case == "hurt":
                        c[36]['hp'] -= 1
                    elif case == "frame":
                        continue
                action = ai.tick(f, s, c, m, (1,))
                if action is None:
                    break
                self.assertNotEqual(action[1][0], A, case)
            self.assertEqual(f, 149 if case == "jump" else 17 if case in ("meter", "no_effect")
                             else 130 if case == "frame" else 129, case)
            self.assertIsNone(ai.active)

    def test_interrupted_body_watch_never_drops_a_visible_sailor(self):
        s, c, m, p = pass_by()
        c[34] = dict(hp=2, role=56, form=56)
        m[34] = dict(m[36], mode=8)
        helper = Counsel()
        helper.room_slots, helper.last = {}, -1
        helper.watch_crane(0, dict(s, phase_byte=4), c, m)
        helper.watch_crane(1, s, c, m)
        self.assertNotIn(34, helper.crane_actors(s, c, m))
        helper.watch_crane(2, dict(s, position_suspended=True), c, m)
        self.assertNotIn(34, helper.crane_actors(s, c, m))
        helper.watch_crane(4, s, c, m)
        self.assertEqual(helper.last, 2)
        m[34]["world_y"] -= 1
        self.assertIn(34, helper.crane_actors(s, c, m))
        m[34]["world_y"] += 1
        s["enemies"].append(dict(slot=7))
        self.assertIn(34, helper.crane_actors(s, c, m))
