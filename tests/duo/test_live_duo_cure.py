"""Snake poison, command handling and resource checks in the Wu corridor."""
import pickle
import unittest

if __package__:
    from .live_duo import Controller
    from .live_duo_cure import Cure
    from .pgm import A, B, C, DOWN, LEFT, RIGHT, UP
    from .test_live_duo_weapons import game
else:
    from live_duo import Controller
    from live_duo_cure import Cure
    from pgm import A, B, C, DOWN, LEFT, RIGHT, UP
    from test_live_duo_weapons import game


class SnakePoison(unittest.TestCase):
    def setUp(self):
        self.s, self.c, self.m = game(chapter=5, phase=2)
        self.s["section_signal"] = 3
        self.p, self.q = self.s["players"].values()
        self.p.update(weapon_id_hint="0x0262", hp_width=104, gauge_full=1)
        self.q.update(hp_width=104, gauge_full=4)
        self.c[28] = dict(role=72, form=72, hp=10)
        self.m[28] = dict(mode=2, world_x=620, world_y=180, vertical_offset=0)
        self.ctrl, self.cure = Controller(), Cure()

    def poll(self, f, keys=(RIGHT, LEFT | A)):
        return self.cure.poll(f, self.s, self.c, self.m, keys, self.ctrl)

    def ticks(self, seats=(1,), end=65):
        for f in range(end+1):
            if f in (1, 65):
                for i in seats:
                    self.c[35+i]["hp"] -= 1
            order = self.poll(f)
            if f < end:
                self.assertIsNone(order)
        return order

    def test_self_hurt_then_free_tick_rolls_and_observes_spend(self):
        self.m[36]["mode"] = 8
        self.assertIsNone(self.ticks(end=64))
        self.m[36]["mode"] = 2
        self.c[36]["hp"] -= 1
        for age, key in enumerate([LEFT]*3 + [LEFT | DOWN]*3 + [DOWN]*3
                                  + [RIGHT | DOWN]*3 + [RIGHT | B]*3 + [0]):
            if age == 14:
                self.m[36]["mode"] = 6
            self.assertEqual(self.poll(65+age)[0], (key, LEFT | A))
        self.p["gauge_full"] = 0
        self.s["effects"] = dict(shared_status_ticks=50)
        self.assertIn("耗一气", self.poll(81)[1])
        self.assertFalse(self.cure.poison)
        self.assertIsNone(self.poll(82))

    def test_partner_poison_turns_first_and_preserves_partner_command(self):
        self.s["sprites"][0] = (0, 0, 64, 64, 1, 1, 0)
        self.assertEqual(self.ticks((2,))[0], (RIGHT, LEFT | A))
        self.s["sprites"][0] = (0, 0, 64, 64, 1, 0, 0)
        for f in range(66, 70):
            self.assertEqual(self.poll(f, (LEFT, RIGHT))[0], (RIGHT, RIGHT))
        self.assertEqual(self.poll(70)[0], (LEFT, LEFT | A))

    def test_healthy_single_keeps_bar_but_double_poison_uses_one(self):
        self.c[36]["hp"] = self.c[37]["hp"] = 69
        self.assertIsNone(self.ticks())
        self.cure = Cure()
        self.assertEqual(self.ticks((1, 2))[0], (LEFT, LEFT | A))

    def test_ordinary_damage_timing_and_discontinuities_do_not_confirm(self):
        for reason in ("bite", "off by one", "gap", "other hit", "hurt", "other player",
                       "room", "no snake", "paused", "healed"):
            with self.subTest(reason=reason):
                self.setUp()
                for f in range(66):
                    if f == 1:
                        self.c[36]["hp"] -= 8 if reason == "bite" else 1
                    if f == 32:
                        if reason == "gap":
                            continue
                        if reason == "other hit":
                            self.c[36]["hp"] -= 8
                        if reason == "healed":
                            self.c[36]["hp"] += 4
                    if f == (64 if reason == "off by one" else 65):
                        self.c[37 if reason == "other player" else 36]["hp"] -= 1
                        if reason == "hurt":
                            self.m[36]["mode"] = 8
                    self.s["section_signal"] = 2 if f == 32 and reason == "room" else 3
                    self.s["pause_combat"] = f == 32 and reason == "paused"
                    self.c[28]["hp"] = 0 if f == 32 and reason == "no snake" else 10
                    self.assertIsNone(self.poll(f))
                self.assertFalse(self.cure.poison)

    def test_failed_turn_expired_tick_and_lost_signals_do_not_repeat_b(self):
        self.s["sprites"][0] = (0, 0, 64, 64, 1, 1, 0)
        self.assertIsNotNone(self.ticks())
        for f in range(66, 70):
            self.assertEqual(self.poll(f)[0][0], RIGHT)
        self.assertIsNone(self.poll(70))
        self.cure = Cure()
        self.m[28]["world_x"] = 850
        self.assertIsNone(self.ticks())
        for f in range(66, 129):
            self.assertIsNone(self.poll(f))
        self.m[28]["world_x"] = 600
        self.assertIsNone(self.poll(129))
        self.assertFalse(self.cure.poison)

    def test_interruptions_release_immediately(self):
        for reason in ("enemy", "panel", "hit", "lost", "shape", "item", "effect", "wrong form"):
            with self.subTest(reason=reason):
                self.setUp()
                self.assertIsNotNone(self.ticks())
                if reason == "enemy":
                    self.m[28]["world_x"] = 850
                if reason == "panel":
                    self.q["panel_closed"] = False
                if reason == "hit":
                    self.c[36]["hp"] -= 8
                if reason == "lost":
                    self.p["position_valid"] = False
                if reason == "shape":
                    self.s["edge_attacks"] = [{"slot": 2}]
                if reason == "item":
                    self.ctrl.tactics.items.pending = object()
                if reason == "effect":
                    self.s["effects"] = dict(shared_status_ticks=50)
                if reason == "wrong form":
                    self.c[36]["form"] = 16
                self.assertIsNone(self.poll(66))
                self.assertIsNone(self.cure.cast)

    def test_no_unconfirmed_team_or_resource_use(self):
        for reason in ("weapon", "third seat", "portrait", "empty", "last bar", "half", "no width"):
            with self.subTest(reason=reason):
                self.setUp()
                if reason == "weapon":
                    self.p["weapon_id_hint"] = "0x024C"
                if reason == "third seat":
                    self.s["players"][3] = dict(self.q)
                if reason == "portrait":
                    self.q["character_id"] = 2
                if reason == "empty":
                    self.p["gauge_full"] = 0
                if reason == "last bar":
                    self.q["gauge_full"] = 0
                if reason == "half":
                    self.c[36]["hp"] = 54
                if reason == "no width":
                    del self.p["hp_width"]
                self.assertIsNone(self.ticks())

    def test_no_hold_when_button_or_meter_is_missing(self):
        self.assertIsNotNone(self.ticks())
        self.assertIsNone(self.poll(66, (C, LEFT)))
        self.cure = Cure()
        self.assertIsNotNone(self.ticks())
        for f in range(66, 87):
            self.poll(f)
        self.assertIsNone(self.poll(87))
        self.assertIsNone(self.cure.cast)
        self.assertIsNone(self.poll(88))

    def test_tomb_last_snake_dies_before_first_tick_then_barrels_block_cast(self):
        self.s.update(chapter=6, section_signal=4)
        self.m[36]["world_y"] = 246
        self.c[29] = dict(role=65, form=65, hp=56)
        self.m[29] = dict(mode=0, world_x=1098, world_y=176, vertical_offset=-23)
        self.assertIsNone(self.poll(0))
        self.c[28]["hp"] = 0
        for f in range(1, 420):
            if f % 64 == 26:
                self.c[37]["hp"] -= 1
            if f > 96:
                self.m[37].update(mode=6, vertical_offset=-32)
            self.assertIsNone(self.poll(f))
        self.assertEqual(self.cure.poison, {2})
        self.c[29]["hp"] = 0
        self.assertIsNone(self.poll(420))
        self.m[37]["vertical_offset"] = 0
        for age, key in enumerate([RIGHT | UP]*6 + [RIGHT]*5 + [LEFT]*3):
            self.assertEqual(self.poll(421+age)[0], (key, LEFT | A))

    def test_tomb_confirms_across_wave_boundary_but_rejects_spikes(self):
        self.s.update(chapter=6)
        self.assertIsNone(self.ticks(end=16))
        self.c[28]["hp"] = 0
        self.s["section_signal"] = 4
        self.m[36]["world_x"] = 1220
        for f in range(17, 66):
            if f == 65:
                self.c[36]["hp"] -= 1
            self.assertIsNone(self.poll(f))
        self.assertEqual(self.cure.poison, {1})
        self.s["section_signal"] = 5
        self.assertIsNone(self.poll(66))
        self.assertFalse(self.cure.poison)

    def test_tomb_requires_recent_snake_to_start_evidence(self):
        self.s.update(chapter=6, section_signal=4)
        self.assertIsNone(self.poll(0))
        self.c[28]["hp"] = 0
        for f in range(1, 198):
            if f in (65, 129, 193):
                self.c[37]["hp"] -= 1
            self.assertIsNone(self.poll(f))
        self.assertFalse(self.cure.last_tick)
        self.assertFalse(self.cure.poison)

    def test_tomb_discontinuous_damage_after_last_snake_cannot_restart(self):
        self.s.update(chapter=6, section_signal=4)
        self.m[28]["world_x"] = 850
        self.assertIsNone(self.ticks())
        self.c[28]["hp"] = 0
        for f in range(66, 300):
            if f in (129, 194, 258):
                self.c[36]["hp"] -= 1
            self.assertIsNone(self.poll(f, (C, LEFT)) if f < 194 else self.poll(f))
        self.assertFalse(self.cure.poison)

    def test_tomb_partner_recovery_and_other_flank_are_checked(self):
        self.s.update(chapter=6, section_signal=4)
        self.m[37]["mode"] = 8
        self.assertIsNone(self.ticks())
        self.m[37]["mode"] = 2
        self.c[29] = dict(role=71, form=71, hp=8)
        self.m[29] = dict(mode=2, world_x=1070, world_y=180, vertical_offset=0)
        self.assertIsNone(self.poll(66))
        self.m[29]["world_x"] = 770
        self.assertIsNotNone(self.poll(67))
        self.m[29]["world_x"] = 850
        self.assertIsNone(self.poll(68))
        self.assertIsNone(self.cure.cast)

    def test_tomb_poison_does_not_carry_from_earlier_chapter(self):
        self.m[28]["world_x"] = 850
        self.assertIsNone(self.ticks())
        self.s["chapter"] = 6
        self.m[28]["world_x"] = 600
        self.assertIsNone(self.poll(66))
        self.assertFalse(self.cure.poison)

    def test_legacy_pilot_without_chapter_or_seen_starts_clean(self):
        self.cure.frame = 10
        self.cure.poison.add(2)
        self.cure.cast = 11, 1
        del self.cure.chapter, self.cure.seen
        self.cure = pickle.loads(pickle.dumps(self.cure))
        self.assertIsNone(self.cure.chapter)
        self.assertIsNone(self.cure.seen)
        self.s.update(chapter=6, section_signal=4)
        self.c[28]["hp"] = 0
        self.assertIsNone(self.poll(11))
        self.assertFalse(self.cure.poison)
        self.assertIsNone(self.cure.cast)
        self.c[28]["hp"] = 10
        self.assertIsNone(self.poll(12))
        self.assertEqual((self.cure.chapter, self.cure.seen), (6, 12))


if __name__ == "__main__":
    unittest.main()
