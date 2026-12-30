"""A real partner can be lost between the well jump and the waterway."""
import unittest
from unittest.mock import patch

if __package__:
    from .live_duo import Controller
    from .live_items import WATER
    from .live_well import BOOK, Well
    from .pgm import A, DOWN, LEFT
    from .test_live_tactics import scene, pack
else:
    from live_duo import Controller
    from live_items import WATER
    from live_well import BOOK, Well
    from pgm import A, DOWN, LEFT
    from test_live_tactics import scene, pack


def canal():
    s, c, m = scene(seat=2)
    s.update(chapter=3, chapter_signal=3, phase_byte=5, section_signal=2,
             enemies=[], chests=[], timer_hint=28, camera=dict(x=450, y=0))
    p = s["players"][2]
    p.update(weapon_id_hint="0x0243", gauge_full=5)
    pack(p, (WATER, 1), *((str(i), 1) for i in range(7)))
    c[28]["hp"] = 0
    c[37]["hp"] = 23
    m[37].update(world_x=774, world_y=168)
    return s, c, m


class Survivor(unittest.TestCase):
    def test_controller_yields_to_one_living_spear_underwater(self):
        s, c, m = canal()
        duo = Controller()
        self.assertEqual(duo.decide(1, s, c, m), (0, LEFT | DOWN))
        self.assertEqual(duo.changban.well.inside, 1)
        s["section_signal"] = 3
        self.assertEqual(duo.decide(2, s, c, m), (0, LEFT | DOWN))

    def test_spare_bottle_in_a_full_pack_needs_a_confirmed_receipt(self):
        s, c, m = canal()
        q = Well()
        m[37].update(world_x=514, world_y=200)
        s["chests"] = [dict(source="stream_2", floating=True, position_valid=True,
                            world_x=570, world_y=200)]
        self.assertEqual(q.survivor(1, s, c, m)[2], A)
        self.assertEqual(q.solo_goals, (WATER,))
        self.assertFalse(q.receipts)
        s["chests"] = []
        s["drops"] = [dict(item_id=WATER, center_x=64, lane_y=200)]
        self.assertEqual(q.survivor(10, s, c, m)[2], A)
        self.assertFalse(q.receipts)
        s["players"][2]["item_candidates"][0]["count"] = 2
        self.assertEqual(q.survivor(12, s, c, m)[1:], (0, LEFT))
        self.assertEqual(q.receipts, {WATER: dict(seat=2, frame=12)})
        s["phase_byte"] = 1
        self.assertIsNone(q.survivor(30, s, c, m))
        self.assertEqual(q.outside, 30)
        self.assertEqual(q.report()["well_missing"], [])

    def test_full_water_stack_needs_no_new_bottle_and_one_free_slot_takes_book(self):
        s, c, m = canal()
        p = s["players"][2]
        p["item_candidates"][0]["count"] = 2
        self.assertEqual(Well().survivor(1, s, c, m)[2], LEFT)
        p["inventory_slot_count"] -= 1
        p["item_candidates"].pop()
        q = Well()
        q.survivor(1, s, c, m)
        self.assertEqual(q.solo_goals, (BOOK,))

    def test_shared_water_limit_remains_one_when_partner_is_present(self):
        s, c, m = canal()
        m[37].update(world_x=514, world_y=200)
        s["players"][1] = dict(character_id=5, lives_with_current=1)
        s["drops"] = [dict(item_id=WATER, center_x=64, lane_y=200)]
        q = Well()
        self.assertIsNone(q.survivor(1, s, c, m))
        self.assertEqual(q._locate(5, s, m, 2, WATER, stack_water=True), 0)

    def test_last_input_filter_only_allows_the_current_confirmed_pickup(self):
        s, c, m = canal()
        duo = Controller()
        p = s["players"][2]
        p.update(center_x=130, lane_y=195)
        m[37].update(world_x=580, world_y=195)
        s["drops"] = [dict(item_id=WATER, center_x=137, lane_y=200)]
        self.assertEqual(duo.decide(10, s, c, m), (0, A))
        self.assertEqual(duo.changban.well.solo_water_at, 10)
        self.assertFalse(duo.changban.well.receipts)
        # Even an ordinary attack requested on the next frame must not
        # inherit a permission to collect any further bottles.
        with patch.object(duo, "_ordinary", return_value=(0, A)):
            self.assertEqual(duo.decide(11, s, c, m), (0, 0))
        p["item_candidates"][0]["count"] = 2
        self.assertEqual(duo.decide(12, s, c, m), (0, LEFT))
        self.assertEqual(duo.changban.well.receipts, {WATER: dict(seat=2, frame=12)})

    def test_exit_is_bounded_and_does_not_turn_a_missing_pickup_into_success(self):
        s, c, m = canal()
        q = Well()
        q.survivor(1, s, c, m)
        s["timer_hint"] = 8
        self.assertEqual(q.survivor(2, s, c, m)[2], LEFT)
        self.assertEqual(q.report()["well_missing"], [WATER])
        s, c, m = canal()
        q = Well()
        s["players"][2]["inventory_slot_count"] = None
        self.assertEqual(q.survivor(1, s, c, m)[2], 0)
        self.assertEqual(q.survivor(160, s, c, m)[2], LEFT)
        self.assertTrue(q.issue)
        self.assertFalse(q.receipts)

    def test_no_interference_when_not_the_last_surviving_spear(self):
        for kind in ("chapter", "section", "role", "other", "transition", "panel", "alert", "prompt"):
            with self.subTest(kind=kind):
                s, c, m = canal()
                if kind == "chapter":
                    s["chapter"] = 2
                elif kind == "section":
                    s["section_signal"] = 0
                elif kind == "role":
                    c[37]["form"] = 32
                elif kind == "other":
                    c[36] = dict(hp=1)
                elif kind == "panel":
                    s["players"][2]["open_panel"] = "items"
                elif kind == "alert":
                    s["boss"] = dict(name="张郃")
                else:
                    s[kind] = "dialogue"
                self.assertIsNone(Well().survivor(1, s, c, m))


if __name__ == "__main__":
    unittest.main()
