"""Read-only control tests. No game instance is needed."""
import unittest
from unittest.mock import patch
if __package__:
    from . import live_deity as spells
    from .pgm import LEFT, RIGHT, UP, DOWN, A, B
else:
    import live_deity as spells
    from pgm import LEFT, RIGHT, UP, DOWN, A, B


def feet(x, y):
    return dict(world_x=x, world_y=y, mode=2, vertical_offset=0)


class Deity(unittest.TestCase):
    def setUp(self):
        face = patch.object(spells.reactions, "face_left", return_value=True)
        self.face = face.start()
        self.addCleanup(face.stop)
        self.target = dict(slot=2, is_boss=True)
        self.p = dict(character_id=7, hp_pixels=95, gauge_full=3, lives_with_current=2,
                      weapon_id_hint="0x0253", position_valid=True, panel_closed=True)
        self.s = dict(chapter_signal=4, phase_byte=15, section_signal=4,
                      players={1: self.p}, boss=dict(slot=2), enemies=[self.target])
        self.c = {36: dict(role=8, form=8, hp=96), 29: dict(role=30, form=30, hp=644)}
        self.m = {36: feet(1117, 209), 29: feet(1039, 204)}
        self.caster = spells.Summons()

    def start(self, i=1):
        return self.caster.start(0, self.s, self.c, self.m, i, self.target)

    def next(self, f, i=1):
        step = self.caster.tick(f, self.s, self.c, self.m, {i})
        if step:
            self.assertEqual(step[0], i)
            return step[1][0]

    def masked(self):
        self.s.update(position_suspended=True, pause_combat=True, enemies=[], boss={"slot": None})
        self.p.update(position_valid=False, gauge_full=2)

    def test_each_managed_seat_keeps_its_own_body_and_target(self):
        for i in range(1, 5):
            self.s["players"] = {i: self.p}
            self.c[i+35], self.m[i+35] = self.c[36], self.m[36]
            self.caster = spells.Summons()
            self.assertEqual(self.start(i)[0], UP)
            self.assertEqual(self.caster.active.slot, 29)
            self.assertEqual(self.next(1, i), UP)
            self.assertIsNone(self.next(2, i%4+1))
            self.assertIsNone(self.next(3, i))

    def test_check_meter_overlay_and_identity_before_following(self):
        self.assertEqual(self.start()[0], UP)
        for f in range(1, 7):
            self.assertEqual(self.next(f), UP if f < 3 else DOWN | B if f < 6 else 0)
        self.masked()
        self.m[36].update(world_x=1117, world_y=206)
        self.m[29].update(world_x=1051)
        for f in range(7, 38):
            self.assertEqual(self.next(f), 0)
        self.assertEqual(self.next(38), LEFT)
        self.m[36]["world_x"] = 1108
        self.assertEqual(self.next(39), A)
        self.c[29]["role"] = 35
        self.assertIsNone(self.next(40))

    def test_failure_to_spend_meter_or_gap_stops_command(self):
        self.start()
        self.assertIsNone(self.next(3))
        self.caster = spells.Summons()
        self.start()
        for f in range(1, 25):
            self.assertIsNotNone(self.next(f))
        self.assertIsNone(self.next(25))

    def test_never_convert_background_pause_into_a_pursuit(self):
        self.start()
        self.masked()
        self.p["gauge_full"] = 3
        self.assertIsNone(self.next(1))
        self.caster = spells.Summons()
        self.assertIsNone(self.start())

    def test_life_loss_or_changed_inventory_or_prompt_interrupts(self):
        for key, value in (("lives_with_current", 1), ("weapon_id_hint", "0x0251"),
                           ("open_panel", "items"), ("character_id", 16)):
            self.caster = spells.Summons()
            self.assertIsNotNone(self.start())
            old = self.p.get(key)
            self.p[key] = value
            self.assertIsNone(self.next(1))
            self.p[key] = old
        self.caster = spells.Summons()
        self.start()
        self.s["prompt"] = "choice"
        self.assertIsNone(self.next(1))

    def test_fire_can_be_followed_with_a_spike_then_yields_on_hurt(self):
        self.m[29]["world_x"] = 1020
        self.assertEqual(self.start()[0], RIGHT)
        for f in range(1, 17):
            self.next(f)
        self.masked()
        for f in range(17, 144):
            self.assertEqual(self.next(f), 0)
        self.assertEqual(self.next(144), DOWN)
        self.c[36]["hp"] -= 1
        self.assertIsNone(self.next(145))

    def test_gan_ning_has_to_be_confirmed_and_one_bar_is_reserved(self):
        self.c[36].update(role=16, form=16)
        self.c[29].update(role=35)
        self.p.update(weapon_id_hint="0x024C", character_id=14, gauge_full=1)
        self.m[29].update(world_x=1092, world_y=226)
        self.assertIsNone(self.start())
        self.p["gauge_full"] = 3
        self.s["boss"]["slot"] = 1
        self.assertIsNone(self.start())
        self.s["boss"]["slot"] = 2
        self.m[29]["mode"] = 3
        self.assertIsNone(self.start())
        self.m[29]["mode"] = 2
        self.assertEqual(self.start()[0], RIGHT)
        self.assertEqual([self.next(f) for f in range(1, 15)],
                         [RIGHT]*2 + [RIGHT | DOWN]*3 + [DOWN]*3 + [LEFT | DOWN]*3 + [LEFT | B]*3)


if __name__ == "__main__":
    unittest.main()
