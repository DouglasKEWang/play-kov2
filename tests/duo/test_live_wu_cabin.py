"""Admission, resource use, and item ownership on the route to Chifeng."""
import unittest

if __package__:
    from .live_wu_cabin import CabinPair, RiderSmoke, GOLD, SMOKE, RIPPLES
    from .live_sword_stern import SwordStern
    from .pgm import B, C, D, DOWN, LEFT
    from .test_live_duo_weapons import at_stern, game
else:
    from live_wu_cabin import CabinPair, RiderSmoke, GOLD, SMOKE, RIPPLES
    from live_sword_stern import SwordStern
    from pgm import B, C, D, DOWN, LEFT
    from test_live_duo_weapons import at_stern, game


def pack(p, head, *extra):
    p.update(inventory_slot_count=1+len(extra), selected_slot=1,
             hud_item_id=head, hud_item_count=1, item_candidates=[
                 dict(id=code, slot=n, count=1) for n, code in enumerate((head, *extra), 1)])


def road():
    s, c, m = game(phase=0)
    s.update(section_signal=0, camera=dict(x=0, y=16))
    pack(s["players"][1], SMOKE)
    s["sprites"][0] = (0, 0, 64, 64, 1, 1, 0)
    m[36].update(world_x=343, world_y=169)
    m[37].update(world_x=342, world_y=173)
    for j, (x, y) in enumerate(((82, 176), (21, 152), (18, 181), (15, 196)), 28):
        c[j] = dict(role=52, hp=93)
        m[j] = dict(world_x=x, world_y=y, mode=2 if j == 28 else 1, vertical_offset=0)
    return s, c, m


class WuDeckTests(unittest.TestCase):
    def test_smoke_once_before_the_charge_and_confirm_debit(self):
        s, c, m = road()
        cover = RiderSmoke()
        self.assertEqual(cover.poll(0, s, c, m)[0], (D, LEFT))
        self.assertFalse(cover.confirmed)
        pack(s["players"][1], "0x021E")
        self.assertEqual(cover.poll(1, s, c, m)[0][0], 0)
        self.assertTrue(cover.confirmed)
        pack(s["players"][1], SMOKE)
        self.assertIsNone(cover.poll(25, s, c, m))

    def test_no_blind_throw_or_throw_during_charge(self):
        s, c, m = road()
        self.assertIsNone(RiderSmoke().poll(0, dict(s, sprites=[]), c, m))
        wet = [*s["sprites"], (0, 0, 0, 0, 0, 0, next(iter(RIPPLES)))]
        self.assertIsNone(RiderSmoke().poll(0, dict(s, sprites=wet), c, m))
        for slot, bad in ((28, dict(mode=3)), (28, dict(world_x=156)),
                          (29, dict(world_x=65534)), (30, dict(world_y=246))):
            changed = {**m, slot: dict(m[slot], **bad)}
            self.assertIsNone(RiderSmoke().poll(0, s, c, changed))
        s["players"][1].update(hud_item_count=2)
        self.assertIsNone(RiderSmoke().poll(0, s, c, m))

    def test_two_one_bar_players_can_throw_on_the_final_grounded_step(self):
        s, c, m = road()
        m[28].update(world_x=111, world_y=183)
        self.assertIsNone(RiderSmoke().poll(0, s, c, m))
        for player in s["players"].values():
            player["gauge_full"] = 1
        self.assertEqual(RiderSmoke().poll(0, s, c, m)[0], (D, LEFT))
        m[28].update(mode=3)
        self.assertIsNone(RiderSmoke().poll(0, s, c, m))

    def test_lamp_last_wave_does_not_spend_meter_or_throw_away_seals(self):
        s, c, m = game(phase=5)
        s.update(section_signal=3, wu_ship=dict(hit=[3, 5]), timer_hint=28)
        stock = ("0x0228", "0x021E", "0x023A", "0x0223", "0x0233", "0x0215", "0x021B")
        pack(s["players"][1], GOLD, *stock)
        c[28] = dict(role=53, hp=105)
        m[28] = dict(world_x=1050, world_y=200, mode=2, vertical_offset=0)
        cabin = CabinPair()
        self.assertEqual(cabin.poll(5, s, c, m)[0][0], DOWN)
        self.assertIsNone(cabin.drop)
        s["timer_hint"] = 9
        c[28]["hp"] = 0
        self.assertEqual(cabin.poll(6, s, c, m)[0][0], B | C)
        protected = CabinPair()
        pack(s["players"][1], "0x0232", *stock)
        protected.poll(7, s, c, m)
        self.assertIsNone(protected.drop)

    def test_aiming_archer_changes_the_low_lane(self):
        s, c, m = game(phase=5)
        s.update(camera=dict(x=0, y=16), wu_ship=dict(hit=[]), timer_hint=80)
        m[36].update(world_x=40, world_y=192, mode=3)
        m[37].update(world_x=85, world_y=219)
        c[28] = dict(role=60, hp=59)
        c[29] = dict(role=60, hp=48)
        m[28] = dict(world_x=400, world_y=185, mode=3, vertical_offset=0)
        m[29] = dict(world_x=32, world_y=189, mode=8, vertical_offset=0)
        self.assertEqual(CabinPair().poll(5, s, c, m)[0][1], DOWN)
        m[28].update(world_x=366, world_y=160, mode=2)
        self.assertNotEqual(CabinPair().poll(5, s, c, m)[0][1], DOWN)

    def test_keep_spear_water_when_full_without_gold(self):
        s, c, m = at_stern()
        c[28]["hp"] = 0
        s.update(drops=[dict(item_id=code, center_x=x, lane_y=217)
                        for code, x in (("0x0223", 157), ("0x0212", 207))])
        p, q = s["players"].values()
        pack(p, "0x0223")
        pack(q, SMOKE, "0x021B", "0x022D", "0x0225", "0x0218", "0x021E", "0x0226", "0x0215")
        q["item_candidates"][2]["count"] = 3
        self.assertEqual(SwordStern().rewards(0, s, c, m)[0], (0, B | C))

    def test_recheck_dragon_and_space_when_spear_closes_the_wheel(self):
        for change in ("gone", "hidden", "collected", "space", "still_needed"):
            with self.subTest(change=change):
                s, c, m = at_stern()
                c[28]["hp"] = 0
                drops = [dict(item_id=code, center_x=x, lane_y=217)
                         for code, x in (("0x0223", 157), ("0x0212", 207))]
                s["drops"] = drops
                p, q = s["players"].values()
                pack(p, "0x0223")
                pack(q, "0x021B", SMOKE, "0x022D", "0x0225", "0x0218", "0x021E", "0x0226", "0x025C")
                q["item_candidates"][2]["count"] = 3
                stern = SwordStern()
                self.assertEqual(stern.rewards(0, s, c, m)[0], (0, C))
                # The open wheel hides every drop, including the dragon.
                s.update(pause_combat=True, drops=[])
                q.update(open_panel="items", panel_closed=False, selected_slot=2,
                         panel_slots=[dict(q["item_candidates"][1], selected=True)])
                self.assertEqual(stern.rewards(14, s, c, m)[0], (0, C))
                s.update(pause_combat=False, drops=drops)
                q.update(open_panel=None, panel_closed=True, hud_item_id=SMOKE)
                if change == "gone":
                    drops.pop()
                elif change == "hidden":
                    drops[1]["lane_y"] = None
                elif change == "collected":
                    q["item_candidates"][4]["id"] = "0x0212"
                elif change == "space":
                    q["item_candidates"].pop(6)
                    q["item_candidates"][-1]["slot"] = 7
                    q["inventory_slot_count"] = 7
                action = stern.rewards(25, s, c, m)[0]
                if change == "still_needed":
                    self.assertEqual(action, (0, B | C))
                    self.assertEqual(stern.rewards(26, s, c, m)[0], (0, 0))
                else:
                    self.assertEqual(action, (0, 0))
                    self.assertIsNone(stern.clear.sent)
                    self.assertTrue(stern.clear.done)

    def test_guard_between_heroes_does_not_get_a_free_wake_up_hit(self):
        s, c, m = game(phase=5)
        s.update(section_signal=2, wu_ship=dict(hit=[3]), timer_hint=28)
        m[36].update(world_x=676, world_y=207)
        m[37].update(world_x=722, world_y=214)
        c[28] = dict(role=61, hp=24)
        m[28] = dict(world_x=693, world_y=193, mode=8, vertical_offset=0)
        pair = CabinPair()
        self.assertEqual(pair.poll(5, s, c, m)[0], (LEFT | DOWN, LEFT | DOWN))
        self.assertNotEqual(pair.poll(45, s, c, m)[0], (LEFT | DOWN, LEFT | DOWN))
        m[28].update(world_x=913)
        fresh = CabinPair()
        fresh.poll(5, s, c, m)
        self.assertIsNone(fresh.retreat)

    def test_delayed_recast_waits_for_the_jump_to_pass_both_seats(self):
        s, c, m = at_stern()
        c[28].update(hp=338)
        c[36].update(hp=72)
        c[37].update(hp=57)
        m[28].update(mode=3, world_x=1106, world_y=221)
        m[36].update(world_x=998, world_y=195)
        m[37].update(world_x=1031, world_y=196)
        pair = SwordStern()
        pair.cast, pair.dodge, pair.from_right = 100, 500, True
        self.assertEqual(pair._wake(540, s, c, m)[0], (0, 0))
        self.assertIsNone(pair.recast)
        m[28].update(world_x=986, vertical_offset=-86)
        pair._wake(555, s, c, m)
        self.assertEqual(pair.recast, 555)
        self.assertFalse(pair.from_right)

    def test_high_health_pair_rejoins_below_the_first_leap(self):
        s, c, m = at_stern()
        m[28].update(mode=1, world_x=557, world_y=221, vertical_offset=-75)
        m[36].update(world_x=606, world_y=177)
        m[37].update(world_x=572, world_y=200)
        c[36]["hp"], c[37]["hp"] = 72, 57
        pair = SwordStern()
        keys, _ = pair.poll(25, s, c, m)
        self.assertEqual(tuple(k & DOWN for k in keys), (DOWN, DOWN))
        self.assertIsNone(pair.cast)
        self.assertTrue(pair.delayed)
        s["players"][2].update(gauge_full=1)
        self.assertIsNone(SwordStern().poll(25, s, c, m))

    def test_guard_dive_with_both_players_on_its_lane(self):
        s, c, m = at_stern()
        c[28].update(hp=0, role=63)
        c[29] = dict(role=63, hp=75)
        m[29] = dict(mode=3, world_x=627, world_y=184, vertical_offset=0)
        m[36].update(world_x=954, world_y=161, mode=6)
        m[37].update(world_x=873, world_y=183)
        keys, _ = SwordStern().poll(0, s, c, m)
        self.assertEqual(tuple(k & DOWN for k in keys), (DOWN, DOWN))
        m[29].update(world_y=217)
        self.assertIsNone(SwordStern().poll(0, s, c, m))

    def test_after_naval_stack_leave_dragon_to_the_spear(self):
        s, c, m = at_stern()
        s.update(section_signal=5, drops=[dict(item_id="0x0212", center_x=142, lane_y=220)])
        c[28]["hp"] = 0
        p, q = s["players"].values()
        pack(p, "0x0223")
        p["item_candidates"][0]["count"] = 2
        pack(q, GOLD, "0x021B", "0x022D", "0x0225", "0x0218", SMOKE, "0x0226", "0x025C")
        stern = SwordStern()
        self.assertIsNone(stern.rewards(1, dict(s, enemies=[{}]), c, m))
        self.assertEqual(stern.rewards(2, s, c, m)[0], (0, B | C))
        pack(q, "0x021B")
        stern.rewards(3, s, c, m)
        self.assertEqual(stern.rewards(4, s, c, m)[0][0], 0)
        pack(q, "0x0212")
        self.assertIsNone(stern.rewards(5, s, c, m))
