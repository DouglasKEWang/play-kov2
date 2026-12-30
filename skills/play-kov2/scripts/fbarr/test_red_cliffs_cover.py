"""Red Cliffs. A mounted wave must not spend an unrelated party's bottle."""
import unittest

if __package__:
    from . import live_tactics as tactics, live_throw as throw, reactions
    from .pgm import D
    from .test_live_tactics import body, pack, scene
else:
    import live_tactics as tactics
    import live_throw as throw
    import reactions
    from pgm import D
    from test_live_tactics import body, pack, scene


class ExhaustedPair(unittest.TestCase):
    def setUp(self):
        self.s, self.c, self.m = scene(who=5)
        self.s.update(chapter=4, chapter_signal=4, phase_byte=0, section_signal=0)
        self.k = self.s["players"][1]
        self.k.update(weapon_id_hint="0x0248", gauge_full=0)
        pack(self.k)
        self.z = dict(self.k, character_id=11, weapon_id_hint="0x0243", center_x=158)
        self.s["players"][2] = self.z
        pack(self.z, (throw.WATER, 1), (throw.GOLD, 1))
        self.c[36]["hp"] = 30
        self.c[37] = dict(role=13, form=13, hp=41)
        self.m[37] = body(160, 188)
        for slot in (28, 29):
            self.c[slot] = dict(role=52, form=52, hp=93)
            self.m[slot] = body(390, 176, mode=1)
        self.pilot = tactics.Tactics(mission=True, last_spear=True)
        self.guard = reactions.Defense()
        self.f = 0

    def tick(self, veto=False, **kwargs):
        self.f += 1
        moves = self.pilot.poll(self.f, self.s, self.c, self.m, self.guard, {}, {1, 2}, **kwargs)
        keys = tuple(moves.get(i, (0,))[0] for i in (1, 2))
        self.pilot.finish(self.f, (0, 0) if veto else keys)
        return keys

    def offered(self):
        return any(a.code == throw.WATER for a in self.pilot._options(
            self.f, self.s, self.c, self.m, {1, 2}))

    def test_requires_two_live_horses_clear_of_both_players(self):
        self.assertTrue(self.offered())
        for slot in (28, 29):
            self.c[slot]["hp"] = 0
            self.assertFalse(self.offered())
            self.c[slot]["hp"] = 93
        self.m[36] = body(240, 188)
        self.assertFalse(self.offered())
        self.m[36] = body(100, 188)
        self.m[37] = body(240, 188)
        self.assertFalse(self.offered())
        self.m[37] = body(160, 188)
        self.c[30] = dict(role=63, hp=12)
        self.assertFalse(self.offered())

    def test_must_be_a_low_exhausted_pair_on_the_approach(self):
        for actor, key, value in (
                (self.s, "chapter", 3), (self.s, "phase_byte", 4), (self.s, "section_signal", 1),
                (self.s, "pause_combat", True), (self.s, "prompt", "choice"),
                (self.k, "gauge_full", 1), (self.z, "gauge_full", 1), (self.z, "lives_with_current", 2),
                (self.k, "weapon_id_hint", "0x024C"), (self.z, "weapon_id_hint", "0x0240"),
                (self.c[36], "hp", 60), (self.c[37], "hp", 0), (self.c[36], "form", 33)):
            with self.subTest(key=key, value=value):
                before, actor[key] = actor[key], value
                self.assertFalse(self.offered())
                actor[key] = before
        self.pilot.last_spear = False
        self.assertFalse(self.offered())

    def test_unconfirmed_or_vetoed_water_cannot_authorize_a_sweep(self):
        self.assertEqual(self.tick(protected=True), (0, 0))
        self.assertEqual(self.tick(veto=True), (0, D))
        self.assertFalse(self.pilot.rider_refilled)
        self.assertEqual(self.tick(), (0, D))
        self.z["gauge_full"] = 5
        self.tick()
        self.assertFalse(self.pilot.rider_refilled)

    def test_receipt_and_a_full_meter_authorize_only_this_approach(self):
        self.assertEqual(self.tick(), (0, D))
        pack(self.z, (throw.GOLD, 1))
        self.z["gauge_full"] = 5
        self.tick()
        self.assertTrue(self.pilot.rider_refilled)
        self.s["phase_byte"] = 1
        self.tick()
        self.assertFalse(self.pilot.rider_refilled)
