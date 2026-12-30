"""The lower lane is only safe once the rear soldier is really down."""
import unittest

if __package__:
    from .live_pair_board import LandingWater, WATER
    from .pgm import A, B, C, D, LEFT, RIGHT, UP, DOWN
else:
    from live_pair_board import LandingWater, WATER
    from pgm import A, B, C, D, LEFT, RIGHT, UP, DOWN


def _pack(n):
    return dict(inventory_slot_count=n,
                item_candidates=[dict(slot=i+1, count=1, id=f"0x{0x0222+i:04X}") for i in range(n)])


class LandingWaterTest(unittest.TestCase):
    def setUp(self):
        self.rule = LandingWater()
        self.fan = dict(lives_with_current=1, weapon_id_hint="0x024D", panel_closed=True, **_pack(8))
        self.spear = dict(lives_with_current=1, weapon_id_hint="0x0243", panel_closed=True,
                          center_x=174, lane_y=197, **_pack(5))
        self.s = dict(chapter=6, chapter_signal=6, phase_byte=4, section_signal=3,
                      players={1: self.fan, 2: self.spear}, camera=dict(x=1481, y=0),
                      enemies=[dict(slot=1, center_x=36, lane_y=188), dict(slot=2, center_x=391, lane_y=204)])
        self.c = {36: dict(role=5, form=5, hp=9), 37: dict(role=13, form=13, hp=46),
                  28: dict(role=56, form=56, hp=0), 29: dict(role=56, form=56, hp=34)}
        self.m = {slot: dict(world_x=x, world_y=y, mode=2, vertical_offset=0)
                  for slot, x, y in ((36, 1026, 198), (37, 1066, 198), (29, 1300, 208))}

    def poll(self, f, keys=(A, RIGHT | DOWN), **kw):
        result = self.rule.poll(f, self.s, self.c, self.m, keys, **kw)
        return result and result[1]

    def test_rear_sprite_cannot_authorize_a_pickup(self):
        self.assertEqual(self.poll(1), (A, LEFT | DOWN))
        self.spear.update(center_x=42, lane_y=213)
        self.s["edge_attacks"] = [dict(slot=1)]
        self.s["drops"] = [dict(item_id="0x022B", center_x=39, lane_y=213)]
        self.assertEqual(self.poll(2), (A, 0))
        self.s["drops"][0]["item_id"] = WATER
        self.assertEqual(self.poll(3), (A, A))
        self.s["drops"] = []
        self.assertIsNone(self.poll(4))
        self.assertIsNone(self.rule.taken)

    def test_rejoin_only_after_receipt_with_a_bounded_blink(self):
        self.poll(1)
        self.s["enemies"] = []
        self.m[37]["world_x"] = 935
        self.spear["item_candidates"].append(dict(id=WATER, slot=6, count=1))
        self.spear["inventory_slot_count"] = 6
        for f in range(2, 13):
            self.assertIsNone(self.poll(f))
        self.s["pause_combat"] = True
        for f in (13, 14):
            self.assertEqual(self.poll(f, (0, 0)), (0, RIGHT | UP))
        self.assertIsNone(self.poll(15, (0, 0)))
        self.s["pause_combat"] = False
        self.m[37]["world_y"] = 184
        self.assertEqual(self.poll(16, (C, 0)), (C, RIGHT))
        self.m[37]["world_x"] = 1011
        self.assertIsNone(self.poll(17))

    def test_no_steering_on_uncertain_or_unsafe_approaches(self):
        for change in ("live", "unknown", "fore", "full", "held", "third", "form", "high", "low",
                       "fighting", "partial", "gap", "other", "busy", "panel", "edge", "lane", "frozen"):
            self.setUp()
            if change == "live":
                self.c[28]["hp"] = 1
            if change == "unknown":
                self.c[28].pop("hp")
            if change == "fore":
                self.m[29]["world_x"] = 1105
            if change == "full":
                self.spear.update(**_pack(8))
            if change == "held":
                self.spear["item_candidates"][0]["id"] = WATER
            if change == "third":
                self.c[38] = dict(hp=10)
            if change == "form":
                self.c[36]["form"] = 26
            if change == "high":
                self.c[36]["hp"] = 30
            if change == "low":
                self.c[37]["hp"] = 6
            if change == "fighting":
                self.m[37]["mode"] = 6
            if change == "partial":
                self.fan["inventory_slot_count"] = 7
            if change == "gap":
                self.m[37]["world_y"] = 208
            if change == "other":
                self.s["chapter"] = 5
            if change == "panel":
                self.fan["open_panel"] = "items"
            if change == "edge":
                self.s["edge_attacks"] = [dict(slot=2)]
            if change == "lane":
                self.s["hit_lanes"] = [dict(seat_candidate=2)]
            if change == "frozen":
                self.s["pause_combat"] = True
            self.assertIsNone(self.poll(1, busy=change=="busy"), change)

    def test_stop_on_a_gap_or_an_expired_drop(self):
        self.poll(1)
        self.assertIsNone(self.poll(3))
        self.setUp()
        for f in range(81):
            self.poll(f)
        self.assertIsNone(self.poll(81))
        self.setUp()
        self.poll(1)
        for f, key in enumerate((B, C, D), 2):
            self.assertIsNone(self.poll(f, (A, key)))
