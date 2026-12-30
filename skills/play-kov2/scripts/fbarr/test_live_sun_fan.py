import unittest

if __package__:
    from .live_sun_fan import BOOK, FAN, LORE, SWORD, SunFan
    from .pgm import A, D, DOWN, LEFT, RIGHT
else:
    from live_sun_fan import BOOK, FAN, LORE, SWORD, SunFan
    from pgm import A, D, DOWN, LEFT, RIGHT


def body(x, y, mode=2, z=0):
    return dict(world_x=x, world_y=y, mode=mode, vertical_offset=z)


def hall():
    rows = [dict(slot=i, id=code, count=1) for i, code in enumerate((FAN, BOOK, LORE), 1)]
    p = dict(character_id=5, lives_with_current=1, weapon_id_hint=SWORD, gauge_full=0,
             inventory_slot_count=3, item_candidates=rows, selected_slot=1, panel_closed=True,
             hud_item_id=FAN, hud_item_count=1)
    s = dict(chapter=5, chapter_signal=7, phase_byte=3, section_signal=6, players={1: p},
             boss=dict(name="孙权", slot=1, hp_width=1408), pause_combat=False, camera=dict(x=900))
    c = {36: dict(role=5, form=5, hp=43), 28: dict(role=9, form=9, hp=1408)}
    return s, c, {36: body(1130, 211), 28: body(1050, 219)}


class FireFanTests(unittest.TestCase):
    def test_require_actual_fight_own_unambiguous_stock_and_single_seat(self):
        for change in (
                lambda s, c, m: s.update(chapter=6),
                lambda s, c, m: s.update(chapter_signal=6),
                lambda s, c, m: s.update(phase_byte=4),
                lambda s, c, m: s.update(section_signal=7),
                lambda s, c, m: s["players"].update({2: {}}),
                lambda s, c, m: s["players"].update({3: {}}),
                lambda s, c, m: c.update({39: dict(hp=14)}),
                lambda s, c, m: c.update({30: dict(role=9, hp=52)}),
                lambda s, c, m: s["players"][1].update(character_id=16),
                lambda s, c, m: s["players"][1].update(weapon_id_hint=FAN),
                lambda s, c, m: s["players"][1].update(gauge_full=1),
                lambda s, c, m: s["players"][1].update(hud_item_id=BOOK),
                lambda s, c, m: s["players"][1]["item_candidates"][1].update(id=LORE),
                lambda s, c, m: s["players"][1]["item_candidates"].pop(),
                lambda s, c, m: m[28].update(mode=1),
                lambda s, c, m: s["boss"].update(slot=None),
                lambda s, c, m: s["boss"].update(name="曹操"),
                lambda s, c, m: c[36].update(form=13),
                lambda s, c, m: c[28].update(form=10)):
            with self.subTest(change=change):
                args = hall()
                change(*args)
                self.assertIsNone(SunFan().poll(17, *args))

    def test_no_book_on_failed_equip_or_unconfirmed_debit(self):
        s, c, m = hall()
        fan = SunFan()
        self.assertEqual(fan.poll(3, s, c, m)[0], D)
        s["boss"]["slot"] = None
        for f in range(4, 47):
            self.assertNotEqual((fan.poll(f, s, c, m) or (None,))[0], D)
        self.assertEqual(fan.wheel.code, FAN)
        self.assertTrue(fan.wheel.done)

    def test_busy_turn_and_enemy_exit_cancel_buttons(self):
        s, c, m = hall()
        s["players"][1]["weapon_id_hint"] = FAN
        s["boss"]["slot"] = None
        s.update(section_signal=7)
        c[29] = dict(role=69, hp=90)
        m[29] = body(1030, 217, 3)
        fan = SunFan()
        fan.stance = "cover"
        self.assertEqual(fan.poll(6, s, c, m)[0], DOWN)
        self.assertEqual(fan.poll(7, s, c, m)[0], DOWN)
        self.assertEqual(fan.poll(8, s, c, m)[0], DOWN | LEFT)
        for f, hp in enumerate((0, 1, 0), 9):
            c[28]["hp"] = hp
            self.assertIsNone(fan.poll(f, s, c, m))
        c[28]["hp"] = 100
        self.assertIsNone(fan.poll(12, s, c, m))

    def test_wind_waits_for_a_real_crossing_and_rechecks_after_gap(self):
        s, c, m = hall()
        s["players"][1]["weapon_id_hint"] = FAN
        c[29] = dict(role=69, hp=64)
        m[29] = body(1300, 217)
        fan = SunFan()
        fan.stance = "pass"
        m[36]["mode"] = 6
        m[28]["mode"] = 3
        self.assertIsNone(fan.poll(16, s, c, m))
        m[28]["world_x"] = 1200
        self.assertEqual(fan.poll(17, s, c, m)[0], 0)
        m[36]["mode"] = 2
        fan.poll(18, s, c, m)
        fan.poll(19, s, c, m)
        self.assertEqual(fan.poll(20, s, c, m)[0], RIGHT | A)
        self.assertIsNone(fan.poll(23, s, c, m))


if __name__ == "__main__":
    unittest.main()
