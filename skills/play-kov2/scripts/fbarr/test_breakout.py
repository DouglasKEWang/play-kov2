"""A health trade belongs to the threatened player. No game files required."""
import unittest

if __package__:
    from . import pgm, reactions
else:
    import pgm
    import reactions


BURST = pgm.A | pgm.B


def foot(x, y, mode=2, z=0):
    return dict(world_x=x, world_y=y, mode=mode, vertical_offset=z)


def case(*players, hp=27):
    s = dict(chapter=2, chapter_signal=2, phase_byte=0, sprites=[], effects={},
             section_signal=0, camera=dict(x=0, y=0), players={}, enemies=[])
    c, m = {}, {}
    for i, char in enumerate(players or (8,), 1):
        role = reactions.PLAYER_ROLES[char]
        s["players"][i] = dict(character_id=char, position_valid=True, center_x=315,
                               lane_y=188, hp_pixels=hp, gauge_full=0)
        c[35+i] = dict(role=role, form=role, hp=hp)
        m[35+i] = foot(315, 188)
    for i, dx in enumerate((55, 6, 120, -141), 1):
        s["enemies"].append(dict(slot=i, is_boss=False))
        c[i+27] = dict(role=53, hp=65)
        m[i+27] = foot(315+dx, 188, 3)
    return s, c, m


class Escape(unittest.TestCase):
    def test_18_roles_and_each_seat_on_its_own(self):
        for character in range(18):
            for i in range(1, 5):
                board = case(*([character]*4))
                ai = reactions.Defense(breakout=True)
                self.assertEqual(ai.poll(1, *board, managed={i}), {i: BURST})
                self.assertEqual(ai.bursting, {i})
                self.assertEqual(ai.poll(2, *board, managed={i}), {i: 0})
                self.assertFalse(ai.escape.attempts[i].confirmed)
                self.assertNotIn(BURST, reactions.Defense().poll(1, *board).values())

    def test_cheaper_options_and_missing_data(self):
        for condition in ("hp", "same side", "one", "ride", "already hit", "different lane",
                          "air", "skill", "dead", "ally", "invalid", "open", "transition",
                          "prompt", "well", "clipped", "duplicate", "inactive", "position"):
            with self.subTest(condition=condition):
                s, c, m = case()
                if condition == "hp":
                    c[36]["hp"] = 8
                elif condition == "same side":
                    m[31]["world_x"] = 352
                elif condition == "one":
                    s["enemies"] = s["enemies"][:1]
                elif condition == "ride":
                    for n in range(28, 32):
                        c[n]["role"] = 52
                elif condition == "already hit":
                    m[29]["mode"] = 8
                elif condition == "different lane":
                    m[29]["world_y"] += 29
                elif condition == "air":
                    m[36]["vertical_offset"] = -5
                elif condition == "skill":
                    m[36]["mode"] = 6
                elif condition == "dead":
                    c[29]["hp"] = 0
                elif condition == "ally":
                    c[36]["form"] = 32
                elif condition == "invalid":
                    m[36].pop("vertical_offset")
                elif condition == "open":
                    s["players"][1]["open_panel"] = True
                elif condition == "clipped":
                    s["players"][1]["position_valid"] = False
                elif condition == "duplicate":
                    s["enemies"][1] = s["enemies"][0]
                elif condition == "inactive":
                    m[28]["mode"] = m[29]["mode"] = 2
                elif condition == "position":
                    s["position_suspended"] = True
                else:
                    s[condition] = True
                self.assertNotIn(BURST, reactions.Defense(breakout=True).poll(1, s, c, m).values())

    def test_grounded_hit_only_when_really_trapped_at_low_health(self):
        for hp in (1, 5, 8, 9, 12, 16):
            s, c, m = case(hp=hp)
            m[36]["mode"] = 8
            ai = reactions.Defense(breakout=True)
            self.assertNotIn(BURST, ai.poll(1, s, c, m).values())
            s["players"][1].update(center_x=405, lane_y=217)
            self.assertEqual(ai.poll(2, s, c, m).get(1) == BURST, hp >= 9)

    def test_passing_a_flank_is_not_an_attack_from_behind(self):
        for role, dx, front, rear in ((59, 50, 0x4E0387, 0x4E0737),
                                      (59, 98, 0x4E0387, 0x4E1739),
                                      (59, 50, 0x4E0387, 0x4E0B6B),
                                      (53, 22, 0x4A0635, 0x4A0635)):
            for face, key in ((1, pgm.RIGHT), (-1, pgm.LEFT)):
                s, c, m = case(7, 5, 11, 2)
                s["enemies"] = s["enemies"][:2]
                for j, (pos, shape) in enumerate(((dx, front), (-46, rear))):
                    c[28+j]["role"] = role
                    m[28+j] = foot(315+face*pos, 188, 3)
                    s["sprites"].append([0, 0, 0, 0, 0, int(face > 0), shape])
                    s["enemies"][j].update(sprite_index=j, shape=shape)
                if dx > 84:
                    s["enemies"].append(dict(slot=3, is_boss=False))
                    m[30] = foot(315+face*26, 203)
                for seat in range(1, 5):
                    ai = reactions.Defense(breakout=True)
                    self.assertEqual(ai.poll(1, s, c, m, managed={seat}), {seat: key | pgm.C})
                    self.assertFalse(ai.escape.attempts)
                    s["sprites"][1][5] ^= 1
                    self.assertEqual(ai.poll(2, s, c, m, managed={seat}), {seat: BURST})
                    s["sprites"][1][5] ^= 1

    def test_hit_stop_preserves_a_paid_burst_but_not_control(self):
        for why in ("resume", "turnover", "death", "transition", "gap", "change"):
            ai = reactions.Defense(breakout=True)
            s, c, m = case(4)
            self.assertEqual(ai.poll(1, s, c, m), {1: BURST})
            m[36]["mode"] = 3
            c[36]["hp"] -= 8
            self.assertEqual(ai.poll(2, s, c, m), {1: 0})
            m[36]["mode"] = 2
            s["pause_combat"] = True
            if why == "death":
                c[36]["hp"] = 0
            if why == "transition":
                s["transition"] = True
            if why == "change":
                s["phase_byte"] = 5
            self.assertFalse(ai.poll(4 if why == "gap" else 3, s, c, m,
                                     managed=set() if why == "turnover" else {1}))
            self.assertFalse(ai.reasons)
            self.assertFalse(ai.bursting)
            self.assertEqual(1 in ai.escape.attempts, why == "resume")
            if why == "resume":
                s["pause_combat"] = False
                self.assertNotEqual(ai.poll(4, s, c, m).get(1), BURST)

    def test_no_double_spend_recover_then_recheck_standing(self):
        ai = reactions.Defense(breakout=True)
        s, c, m = case(8, 11)
        self.assertEqual(ai.poll(1, s, c, m), {1: BURST})
        m[36]["mode"] = 3
        c[36]["hp"] -= 8
        self.assertEqual(ai.poll(2, s, c, m), {1: 0})
        self.assertTrue(ai.escape.attempts[1].confirmed)
        m[36]["mode"] = 2
        for f in range(3, 155):
            self.assertNotEqual(ai.poll(f, s, c, m, managed={1}).get(1), BURST)
        enemies, s["enemies"] = s["enemies"], []
        for f in range(155, 179):
            ai.poll(f, s, c, m, managed={1})
        s["enemies"] = enemies
        self.assertEqual(ai.poll(179, s, c, m, managed={1}), {1: BURST})

    def test_return_control_and_death_clear_seat_history(self):
        for before, after in ((1, 4), (4, 1), (2, 1), (2, 4)):
            s, c, m = case(8, 11, 5, 7)
            ai = reactions.Defense(breakout=True)
            self.assertEqual(ai.poll(1, s, c, m, managed={before}), {before: BURST})
            self.assertEqual(ai.poll(2, s, c, m, managed={after}), {after: BURST})
            c[35+after]["hp"] = 0
            self.assertEqual(ai.poll(3, s, c, m, managed={after}), {})
            self.assertFalse(ai.escape.attempts)
            self.assertFalse(ai.escape.recent)


if __name__ == "__main__":
    unittest.main()
