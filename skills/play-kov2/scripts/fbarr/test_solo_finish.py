"""A cold mission needs evidence for the final fight and a subsequent result."""
import unittest

if __package__:
    from .solo_finish import Finale, Journey
else:
    from solo_finish import Finale, Journey


def board(amount, total=None):
    rows = [[0, 0, 112, 84, 29, 0, 0x68C403], [8, 90, 96, 17, 13, 0, 0x5694FF]]
    rows += [[204-12*i, 90, 16, 16, 12, 0, 0x568FFF+int(n)*20]
             for i, n in enumerate(reversed(str(amount)))]
    return dict(sprites=rows, players={1: dict(score=total if total is not None else 52000000+amount)})


class Evidence(unittest.TestCase):
    def test_bag_highs_exclude_drops_spent_uses_and_incomplete_readings(self):
        log = Journey(0, 0)
        seal = dict(slot=1, id="0x0230", count=1)
        p = dict(character_id=0, lives_with_current=2, position_valid=True,
                 inventory_slot_count=1, item_candidates=[seal])
        s = dict(chapter=2, players={1: p}, drops=[dict(item_id="0x023E")])
        c = {36: dict(role=0, form=0, hp=88)}
        for f in (1, 2, 3):
            log.observe(f, s, c)
        seal["count"] = 2
        log.observe(4, s, c)
        p.update(inventory_slot_count=2)
        log.observe(5, s, c)
        p.update(inventory_slot_count=1)
        log.observe(6, s, c)
        self.assertEqual(len(log.inventory), 1)
        p.update(open_panel=True)
        log.observe(7, s, c)
        p.update(open_panel=False)
        for f in (8, 9, 10):
            log.observe(f, s, c)
        seal["count"] = 1
        for f in (11, 12):
            log.observe(f, s, c)
        self.assertEqual(log.report()["inventory_highs"], [
            dict(frame=1, chapter=2, id="0x0230", name="夏侯惇令", count=1),
            dict(frame=8, chapter=2, id="0x0230", name="夏侯惇令", count=2)])
        self.assertFalse(log.weapons)

    def test_vote_does_not_imply_a_route_or_a_weapon(self):
        log = Journey(14, 16)
        p = dict(character_id=14, lives_with_current=2,
                 item_candidates=[dict(id="0x024D", count=1)])
        s = dict(chapter=4, chapter_signal=4, prompt="choice", players={1: p})
        c = {36: dict(role=16, form=16, hp=110)}
        log.observe(1, s, c)
        s["choice_marks"] = dict(A=True, B=True)
        log.observe(2, s, c)
        s["choice_marks"] = dict(A=False, B=True)
        log.observe(3, s, c)
        log.observe(4, s, c)
        self.assertEqual(log.votes, [dict(frame=3, chapter=4, button="B")])
        self.assertEqual(log.weapons, [])
        self.assertEqual(len(log.chapters), 1)
        s.update(chapter_signal=7, chapter=5, prompt=None)
        p["weapon_id_hint"] = "0x024D"
        log.observe(5, s, c)
        c[36]["role"] = 26
        log.observe(6, s, c)
        log.observe(7, s, c)
        c[36]["role"] = 16
        log.observe(8, s, c)
        self.assertEqual(log.weapons, [])
        log.observe(9, s, c)
        log.observe(10, s, c)
        self.assertEqual(log.report()["weapons"], [dict(frame=8, chapter=5, id="0x024D")])
        self.assertEqual([v["branch"] for v in log.chapters], [None, "吴"])
        p.update(character_id=5, weapon_id_hint="0x0248")
        s.update(chapter_signal=6, chapter=6)
        log.observe(11, s, c)
        log.observe(12, s, c)
        self.assertEqual((len(log.chapters), len(log.weapons)), (2, 1))


class Mission(unittest.TestCase):
    def setUp(self):
        self.finale = Finale()
        self.s = dict(chapter_signal=6, chapter=6, phase_byte=8, section_signal=9,
                      players={1: {"lives_with_current": 1, "score": 52000000}})
        self.c = {28: {"role": 9, "hp": 704}, 29: {"role": 22, "hp": 704},
                  36: {"role": 9, "form": 9, "hp": 62}}

    def test_second_seat_needs_its_own_panel_and_confirmed_personal_total(self):
        result = Finale(seat=2)
        s, c = self.s, self.c
        s["players"] = {2: {"lives_with_current": 1, "score": 55180500}}
        c[36]["hp"] = 0
        c[37] = dict(role=13, form=13, hp=9)
        result.observe(1, s, c)
        c[29]["hp"] = 0
        result.observe(2, s, c)
        c[28]["hp"] = 0
        result.observe(3, s, c)
        # An absent left panel and a clipped digit are both normal here.
        rows = board(48346000)["sprites"]
        right = [[x + 224, *fields] for x, *fields in rows]
        right.append([-48, -48, 16, 16, 12, 0, 0x568FFF])
        players = {1: {"score": 3241600}, 2: {"score": 103526500}}
        for step, sprite in enumerate((rows, rows, right[1:], right[1:]), start=4):
            self.assertIsNone(result.observe(step, dict(sprites=sprite, players=players), {}))
        self.assertIsNone(result.observe(8, dict(sprites=right, players=players), {}))
        evidence = result.observe(9, dict(sprites=right, players=players), {})
        self.assertEqual(evidence["defeated"], {"曹操": 2, "孙权": 3})
        self.assertEqual((evidence["hp"], evidence["lives"]), (9, 1))
        self.assertEqual((evidence["bonus"], evidence["total"]), (48346000, 103526500))

    def test_only_supported_finale_panels(self):
        for seat in (0, 3, True, None):
            with self.assertRaises(ValueError):
                Finale(seat=seat)

    def test_check_both_opponents_independent_of_the_players_character(self):
        end, s, c = self.finale, self.s, self.c
        self.assertIsNone(end.observe(1, s, c))
        c[29]["hp"] = 0
        self.assertIsNone(end.observe(2, s, c))
        del c[29]
        self.assertIsNone(end.observe(3, s, c))
        c[28]["hp"] = 0
        self.assertIsNone(end.observe(4, s, c))
        self.assertIsNone(end.observe(5, board(0), {}))
        self.assertIsNone(end.observe(6, board(54584900, 52000000), {}))
        self.assertIsNone(end.observe(7, board(54584900), {}))
        result = end.observe(8, board(54584900), {})
        self.assertEqual((result["bonus"], result["total"], result["settled"]), (54584900, 106584900, 8))
        self.assertEqual(result["defeated"], {"曹操": 2, "孙权": 4})
        self.assertEqual((result["scoreboard"], result["hp"], result["lives"]), (5, 62, 1))

    def test_one_player_needs_the_panel_and_real_score_after_both_opponents(self):
        end, s, c = self.finale, self.s, self.c
        rows = [[0, 0, 112, 84, 29, 0, 0x68C403], [8, 90, 96, 17, 13, 0, 0x5694FF]]
        rows += [[120+12*i, 90, 16, 16, 12, 0, 0x568FFF+n*20] for i, n in enumerate((2, 6, 0, 7, 2, 8, 0, 0))]
        self.assertIsNone(end.observe(8, dict(chapter_signal=5, sprites=rows), {}))
        end.observe(9, s, c)
        c[28]["hp"] = c[29]["hp"] = 0
        end.observe(10, s, c)
        for part in (rows[:2], rows[1:], rows[:1]+rows[2:]):
            self.assertIsNone(end.observe(11, dict(sprites=part), {}))
        for frame in (12, 13):
            self.assertIsNone(end.observe(frame, board(26072800, 52000000), {}))
        self.assertIsNone(end.observe(14, board(26072800), {}))
        self.assertIsNone(end.observe(16, board(26072800), {}))
        self.assertEqual(end.observe(17, board(26072800), {})["scoreboard"], 12)

    def test_missing_sprite_out_of_room_or_lost_credit_never_counts(self):
        for signal, phase, hp in ((5, 4, 62), (7, 3, 62), (6, 8, 0)):
            end = Finale()
            s = dict(self.s, chapter_signal=signal, phase_byte=phase)
            end.observe(1, s, self.c)
            end.observe(2, s, {})
            last = {28: {"role": 9, "hp": 0}, 29: {"role": 22, "hp": 0}, 36: {"hp": hp}}
            end.observe(3, s, last)
            self.assertIsNone(end.observe(4, board(26072800), {}))
            self.assertIsNone(end.observe(5, board(26072800), {}))

    def test_previous_wave_and_slot_reuse_are_not_deaths(self):
        end, s, c = self.finale, self.s, self.c
        end.observe(10, s, c)
        c[28] = dict(role=51, hp=0)
        c[29]["hp"] = 0
        end.observe(11, s, c)
        self.assertIsNone(end.observe(12, board(26072800), {}))
        c[28] = dict(role=9, hp=0)
        end.observe(13, s, c)
        c[29]["hp"] = 350
        end.observe(14, s, c)
        self.assertIsNone(end.observe(15, board(26072800), {}))
        self.assertIsNone(end.observe(16, board(26072800), {}))

    def test_medallion_fight_is_separate_from_ordinary_lu_bu(self):
        for role in (40, 46):
            end = Finale()
            c = {28: dict(role=role, hp=1408), 36: dict(hp=17)}
            end.observe(1, self.s, c)
            c[28]["hp"] = 0
            end.observe(2, self.s, c)
            self.assertIsNone(end.observe(3, board(10561000), {}))
            evidence = end.observe(4, board(10561000), {})
            self.assertEqual(bool(evidence), role == 46)


if __name__ == "__main__":
    unittest.main()
