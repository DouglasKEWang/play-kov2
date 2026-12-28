"""No game required. The solo layer owns one short response or yields."""
import unittest

if __package__:
    from . import solo_duel as duel
    from .live_solo import Pilot
    from .solo_counsel import observed
    from .test_live_chain import scene
    from .pgm import A, B, C, DOWN, LEFT, RIGHT, UP
else:
    import solo_duel as duel
    from live_solo import Pilot
    from solo_counsel import observed
    from test_live_chain import scene
    from pgm import A, B, C, DOWN, LEFT, RIGHT, UP


def encounter(role=6, weapon="0x024E", gaps=(26, 46, 89)):
    s, c, m, p, e = scene(role, target=53)
    p.update(weapon_id_hint=weapon, gauge_full=2)
    s.update(chapter=2, chapter_signal=2, enemies=[])
    for i, x in enumerate(gaps, 1):
        c[27+i] = dict(c[28], hp=60)
        m[27+i] = dict(m[28], world_x=m[36]["world_x"]+x)
        s["enemies"].append(dict(e, slot=i, center_x=p["center_x"]+x))
    return s, c, m


class Single(unittest.TestCase):
    def test_defend_even_during_a_sprite_gap(self):
        for role in duel.reactions.PLAYER_ROLES:
            s, c, m, p, e = scene(role, gap=253, target=29)
            s.update(boss={"name": "夏侯惇", "slot": 1}, enemies=[])
            m[28].update(world_y=171, mode=3, attack_group=4)
            d = duel.Duel()
            self.assertEqual(d.decide(0, s, c, m)[0], DOWN)
            m[28]["world_y"] = 182
            self.assertEqual(d.decide(1, s, c, m)[0], 0)
            m[28].update(mode=2)
            self.assertIsNone(d.decide(2, s, c, m))

    def test_turn_into_ground_attack_then_recheck_slot(self):
        s, c, m, p, e = scene(gap=-72, target=29)
        s["boss"] = {"name": "夏侯惇", "slot": 1}
        m[28].update(mode=3, attack_group=2)
        d = duel.Duel()
        self.assertEqual(d.decide(10, s, c, m)[0], LEFT | C)
        m[28]["world_x"] += 144
        self.assertEqual(d.decide(11, s, c, m)[0], RIGHT | C)
        s["boss"]["slot"] = 2
        self.assertIsNone(d.decide(12, s, c, m))
        s["boss"]["slot"] = 1
        c[28]["hp"] = 1
        self.assertIsNone(d.decide(13, s, c, m))

    def test_freeze_only_one_wave_per_cooldown(self):
        s, c, m = encounter()
        d = duel.Duel()
        keys = [d.decide(f, s, c, m)[0] for f in range(9)]
        self.assertEqual(keys, [DOWN]*3+[DOWN | RIGHT]*3+[RIGHT | B]*3)
        c[36]["hp"] -= 1
        self.assertEqual(d.decide(9, s, c, m)[0], 0)
        self.assertIsNone(d.decide(10, s, c, m))
        self.assertIsNone(d.decide(180, s, c, m))
        self.assertEqual(d.decide(260, s, c, m)[1], "暴雪术")

    def test_short_intercept_cancels_unsent_wave_prefix(self):
        # Hidden Pang Tong's forward+A replaces the first three frames
        # (down) of the boulder spell. Never send the rest on its own.
        s, c, m = encounter(19, "0x0252")
        ai = Pilot()
        ai.counsel.owner = 19
        ai.counsel.lookup = {observed(s, c, m, pose=True): "截击"}
        for f in range(3):
            self.assertEqual(ai.decide(f, s, c, m), (RIGHT | A,))
        cooldown = ai.duel.ready_at
        self.assertGreater(cooldown, 9)
        self.assertIsNone(ai.duel.cast)
        m[28]["world_x"] += 1
        s["enemies"][0]["center_x"] += 1
        for f in range(3, 10):
            self.assertFalse(ai.decide(f, s, c, m)[0] & B)
        self.assertEqual(ai.duel.ready_at, cooldown)

    def test_spend_a_single_bar_and_stop_on_interruption(self):
        for change in ("hurt", "foe", "cost", "turn", "miss", "life", "weapon", "menu"):
            d = duel.Duel()
            s, c, m = encounter(gaps=(-26, -46, -89))
            p = s["players"][1]
            s["sprites"][0][5] = 1
            for f in range(6):
                self.assertEqual(d.decide(f, s, c, m)[0], DOWN if f < 3 else LEFT | DOWN)
            if change == "hurt":
                c[36]["hp"] -= 1
            elif change == "foe":
                c[28]["hp"] = 0
            elif change == "cost":
                p["gauge_full"] = 1
            elif change == "turn":
                m[28]["world_x"] += 54
            elif change == "life":
                p["lives_with_current"] = 1
            elif change == "weapon":
                p["weapon_id_hint"] = "0x024F"
            elif change == "menu":
                p["open_panel"] = "items"
            action = d.decide(7 if change == "miss" else 6, s, c, m)
            self.assertFalse(action and action[0] & B, change)

    def test_never_pay_for_two_foes_or_a_fallen_or_hidden_third(self):
        for change in ("down", "air", "offscreen", "slot", "ally", "boss", "distant", "reserve", "opening"):
            s, c, m = encounter()
            if change == "down":
                m[30]["mode"] = 8
            elif change == "air":
                m[30]["vertical_offset"] = -47
            elif change == "offscreen":
                s["enemies"][-1]["center_x"] = 455
            elif change == "slot":
                s["enemies"][-1]["slot"] = 1
            elif change == "ally":
                c[30]["role"] = 64
            elif change == "boss":
                s["boss"] = {"name": "曹仁", "slot": 4}
            elif change == "distant":
                m[30]["world_y"] += 60
            elif change == "reserve":
                s["players"][1]["gauge_full"] = 1
            elif change == "opening":
                s["chapter"] = 1
            self.assertIsNone(duel.Duel().decide(0, s, c, m), change)

    def test_weapon_gate_and_spear_target(self):
        self.assertEqual(set(duel.WAVES), set(duel.reactions.PLAYER_ROLES))
        for role in (2, 13):
            self.assertNotEqual(duel.WAVES[role][0], "46B")
            self.assertIsNone(duel.Duel().decide(1, *encounter(role, "0x025C")))
        for role in (9, 20):
            self.assertIsNone(duel.Duel().decide(1, *encounter(role, "0x0255")))
        self.assertIsNone(duel.Duel().decide(1, *encounter(16, "0x0261")))
        self.assertIsNone(duel.Duel().decide(1, *encounter(6, None)))

    def test_give_up_on_transition_menu_and_transform(self):
        for marker in ("pause_combat", "prompt", "transition", "position_suspended", "exit_hint"):
            s, c, m = encounter()
            s[marker] = True
            self.assertIsNone(duel.Duel().decide(0, s, c, m))
        s, c, m = encounter()
        c[36]["role"] = 29
        self.assertIsNone(duel.Duel().decide(0, s, c, m))


if __name__ == "__main__":
    unittest.main()
