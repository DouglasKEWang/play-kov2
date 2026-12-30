"""State-only checks for the optional medicine on the direct Wei deck."""
import unittest

if __package__:
    from . import live_wei_medicine as med, live_items as items
    from .live_inventory import Items, WEILINGXIAN
    from .pgm import A, B, C, D, RIGHT, UP
    from .test_live_duo import pair, stack
else:
    import live_wei_medicine as med
    import live_items as items
    from live_inventory import Items, WEILINGXIAN
    from pgm import A, B, C, D, RIGHT, UP
    from test_live_duo import pair, stack


class MedicineTests(unittest.TestCase):
    def setUp(self):
        self.s, self.c, self.m = pair()
        self.s.update(chapter=4, chapter_signal=4, phase_byte=12, timer_hint=23, enemies=[], boss=None,
                      camera=dict(x=640, y=20), drops=[dict(item_id=WEILINGXIAN, center_x=100, lane_y=195)])
        self.c.pop(28)
        self.c[36]["hp"] = 20
        self.p = self.s["players"][1]
        self.p.update(inventory_slot_count=0, panel_closed=True, lives_with_current=1)
        self.m[36].update(world_x=740, world_y=215, vertical_offset=0)
        self.m[37].update(world_x=850, world_y=200, vertical_offset=0)
        self.task, self.wheel = med.WeiMedicine(), Items()

    def key(self, f=0):
        move = self.task.poll(f, self.s, self.c, self.m, self.wheel)
        return move[0] if move else None

    def full(self, extra=items.HERB):
        codes = ("0x021F", items.WATER, extra, items.FIRE, "0x0225", "0x0223")
        self.p.update(inventory_slot_count=8,
                      item_candidates=[dict(id=code, count=1, slot=i+1) for i, code in enumerate(codes)],
                      spent_seals=[dict(id=code, count=0, slot=i+7) for i, code in
                                   enumerate((items.XIAHOU_SEAL, items.CAO_REN_SEAL))])

    def cycle(self, code):
        self.full(code)
        self.assertEqual(self.key(), C)
        row = dict(slot=3, id=code, count=1, selected=False, direction=6)
        self.s["pause_combat"] = True
        self.p.update(panel_slots=[row], panel_closed=False, open_panel="items")
        self.assertEqual(self.key(9), RIGHT)
        row["selected"] = True
        self.assertEqual(self.key(13), C)
        self.s["pause_combat"] = False
        self.p.update(panel_slots=[], panel_closed=True, open_panel=None, selected_slot=3,
                      hud_item_id=code, hud_item_count=1)

    def test_collect_by_foot_position_despite_briefly_hidden_clock(self):
        self.m[36].update(world_x=717, world_y=247)
        self.assertEqual(self.key(), RIGHT | UP)
        self.s["timer_hint"] = None
        self.m[36].update(world_x=738, world_y=216)
        self.assertEqual(self.key(1), A)
        self.assertEqual(self.key(2), 0)

    def test_empty_seals_still_occupy_two_slots(self):
        self.cycle(items.HERB)
        self.assertEqual(self.key(19), B | C)
        self.assertEqual(self.key(33), 0)
        self.assertIsNone(self.key(54))
        self.assertTrue(self.task.done)

    def test_no_discard_if_missing_slot_or_uncertain_hud(self):
        self.full()
        self.p["spent_seals"].pop()
        self.assertIsNone(self.key())
        self.cycle(items.HERB)
        self.p["hud_item_id"] = items.WATER
        self.assertFalse(self.key(19))
        self.assertIsNone(self.task.tossed)

    def test_no_sword_before_equipping_fan_or_after_weapon_changes(self):
        self.full(med.SWORD)
        self.assertIsNone(self.key())
        self.p["weapon_id_hint"] = med.FAN
        self.cycle(med.SWORD)
        self.p["weapon_id_hint"] = med.SWORD
        self.assertFalse(self.key(19))
        self.assertIsNone(self.task.tossed)

    def test_starter_must_be_positively_selected_and_replaceable(self):
        self.p["weapon_id_hint"] = med.FAN
        self.cycle(med.SWORD)
        self.assertEqual(self.key(19), B | C)

    def test_only_first_seat_on_a_clear_deck_and_last_life(self):
        for state in (dict(phase_byte=11), dict(phase_byte=15), dict(chapter=3), dict(timer_hint=7),
                      dict(prompt="dialogue"), dict(enemies=[{}]), dict(hit_lanes=[{}]), dict(drops=[])):
            self.assertIsNone(self.task.poll(0, dict(self.s, **state), self.c, self.m, self.wheel))
        self.c[28] = dict(role=63, hp=60)
        self.m[28]["world_x"] = 810
        self.assertIsNone(self.key())
        self.c.pop(28)
        self.p["lives_with_current"] = 2
        self.assertIsNone(self.key())
        self.p["lives_with_current"] = 1
        self.c[36]["hp"] = 40
        self.assertIsNone(self.key())

    def test_single_d_and_stock_receipt_on_the_shared_wheel(self):
        stack(self.p, WEILINGXIAN)
        self.s["drops"] = []
        self.assertEqual(self.key(5), D)
        self.wheel.finish(5, (D, 0))
        self.assertEqual(self.key(6), 0)
        self.p.update(inventory_slot_count=0, item_candidates=[])
        self.c[36]["hp"] += 30
        self.assertIsNone(self.key(10))
        self.assertIsNone(self.wheel.pending)
        self.assertEqual(self.wheel.stats["1P 威灵仙消耗"], 1)
        self.assertIsNone(self.key(15))
