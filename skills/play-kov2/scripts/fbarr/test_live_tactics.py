import unittest

if __package__:
    from . import live_squad, live_tactics as tactics, live_throw as throw, live_well, reactions
    from .pgm import A, B, C, D, LEFT, RIGHT, DOWN, UP
else:
    import live_squad
    import live_tactics as tactics
    import live_throw as throw
    import live_well
    import reactions
    from pgm import A, B, C, D, LEFT, RIGHT, DOWN, UP


def pack(player, *rows, selected=1):
    slots = [dict(slot=k, id=code, count=n) for k, (code, n) in enumerate(rows, 1)]
    cur = slots[selected-1] if slots else {}
    player.update(item_candidates=slots, selected_slot=selected if slots else None,
                  inventory_slot_count=len(slots), hud_item_count=cur.get("count"),
                  hud_item_id=cur.get("id"))


def body(x, y, mode=2, z=0):
    return dict(world_x=x, world_y=y, mode=mode, vertical_offset=z, attack_group=0)


def scene(code=throw.GOLD, who=11, seat=1):
    role = reactions.PLAYER_ROLES[who]
    p = dict(character_id=who, lives_with_current=1, hp_pixels=80, position_valid=True,
             panel_closed=True, open_panel=None, sprite_index=0, center_x=130,
             lane_y=174, gauge_full=3, weapon_id_hint=None)
    pack(p, (code, 3))
    s = dict(camera=dict(x=0, y=16), chapter=None, chapter_signal=8, phase_byte=0, section_signal=0,
             pause_combat=False, transition=None, position_suspended=False, prompt=None,
             players={seat: p}, sprites=[[100, 94, 64, 80, 8, 0, 1], [247, 93, 64, 80, 9, 1, 2]],
             boss=None, second_boss=None, enemies=[dict(slot=1, is_boss=False, shape=2,
             sprite_index=1, center_x=279, lane_y=173, xywh=[247, 93, 64, 80])], drops=[])
    c = {seat+35: dict(role=role, form=role, hp=80), 28: dict(role=29, form=29, hp=352)}
    m = {seat+35: body(133, 190), 28: body(280, 189)}
    return s, c, m


def gang(s, c, m):
    c[28] = dict(role=59, form=59, hp=55)
    for slot, x, y, mode, z in [(2, 196, 185, 2, 0), (3, 154, 179, 1, -15)]:
        s["enemies"].append(dict(slot=slot, is_boss=False, center_x=x, lane_y=y-16,
                                 xywh=[x-24, y-75, 48, 60]))
        c[slot+27] = c[28].copy()
        m[slot+27] = body(x, y, mode, z)


class WhiteTiger(unittest.TestCase):
    def setUp(self):
        self.a = tactics.Tactics(mission=True, last_spear=True)
        self.s, self.c, self.m = scene(seat=2)
        self.s.update(chapter=5, chapter_signal=7, phase_byte=3, section_signal=5,
                      boss=dict(name="孙权", slot=1, hp_width=1408))
        self.p = self.s["players"][2]
        self.p.update(gauge_full=0, weapon_id_hint="0x0243")
        self.c[37]["hp"] = 31
        self.c[28].update(role=9, form=9, hp=1408)
        self.m[28] = body(132, 208)
        pack(self.p, (tactics.WHITE_TIGER, 1))

    def options(self):
        return [a for a in self.a._options(10, self.s, self.c, self.m, {2})
                if a.code == tactics.WHITE_TIGER]

    def test_white_tiger_requires_the_live_item_and_a_real_receipt(self):
        aim, = self.options()
        i, ids = self.a.items, {2: (11, 13, 1)}
        self.assertEqual(D, i.start(10, self.s, self.c, ids, aim)[0])
        i.finish(10, (0, D))
        i.observe(11, self.s, self.c, self.m, ids, {2})
        self.assertFalse(i.events)
        self.assertIsNotNone(i.pending)
        pack(self.p)
        i.observe(15, self.s, self.c, self.m, ids, {2})
        self.assertIsNone(i.pending)
        self.assertEqual([(e["move"], e["before"], e["after"]) for e in i.events],
                         [("白虎神器", 1, 0)])

    def test_no_wheel_no_throw_before_landing_or_after_the_attack_starts(self):
        for row, key, other in (
                (self.m[28], "mode", 1), (self.m[28], "mode", 3),
                (self.m[28], "vertical_offset", -27), (self.m[28], "world_x", 356),
                (self.c[28], "hp", 1305), (self.c[28], "form", 13), (self.s, "boss", None),
                (self.s, "section_signal", 6), (self.s, "pause_combat", True),
                (self.p, "weapon_id_hint", "0x0242"), (self.p, "gauge_full", 1),
                (self.p, "hud_item_id", "0x0215"), (self.p, "panel_closed", False),
                (self.p, "hud_item_count", 2), (self.p, "inventory_slot_count", 2),
                (self.p, "lives_with_current", 2)):
            with self.subTest(key=key, other=other):
                old = row[key]
                row[key] = other
                self.assertFalse(self.options())
                row[key] = old
        self.c[36] = dict(hp=8)
        self.assertFalse(self.options())


class LastBridgeWater(unittest.TestCase):
    def setUp(self):
        self.a = tactics.Tactics(mission=True, last_spear=True)
        self.s, self.c, self.m = scene(who=11, seat=2)
        self.s.update(chapter=3, phase_byte=1, section_signal=4)
        self.p = self.s["players"][2]
        self.p.update(gauge_full=1, weapon_id_hint="0x0243")
        self.c[37]["hp"] = 17
        self.c[28].update(role=41, form=41)
        self.m[28]["world_x"] = 315
        pack(self.p, (throw.WATER, 1))

    def water(self):
        return [a.seat for a in self.a._options(18, self.s, self.c, self.m, {2})
                if a.code == throw.WATER]

    def test_confirm_stock_and_recheck_the_gap_before_drinking(self):
        self.assertEqual(self.water(), [2])
        self.c[29] = dict(role=32, hp=1)
        self.assertEqual(self.water(), [2])
        self.c[29]["hp"] = 21
        self.assertFalse(self.water())
        self.c[29] = dict(role=56, hp=40)
        self.assertFalse(self.water())
        self.m[29] = body(220, 191)
        self.assertFalse(self.water())
        self.m[29]["world_y"] = 248
        self.assertEqual(self.water(), [2])
        self.s["players"][1] = dict(lives_with_current=1)
        self.assertFalse(self.water())

    def test_no_hand_off_or_drinking_into_an_attack(self):
        for row, k, value in ((self.p, "gauge_full", 3), (self.p, "weapon_id_hint", None),
                              (self.p, "panel_closed", False), (self.s, "hit_lanes", [1]),
                              (self.c[37], "hp", 70), (self.p, "lives_with_current", 2)):
            old, row[k] = row.get(k), value
            self.assertFalse(self.water(), k)
            row[k] = old
        pack(self.p, (throw.WATER, 2))
        self.assertFalse(self.water())
        pack(self.p, (throw.WATER, 1))
        self.a = tactics.Tactics(mission=True, last_spear=True, recruit_zhang_he=True)
        self.assertFalse(self.water())


class SternReserves(unittest.TestCase):
    def setUp(self):
        self.s, self.c, self.m = scene(who=5)
        self.s.update(chapter=4, phase_byte=10, section_signal=3)
        self.c[36]["hp"] = 28
        self.c[37] = dict(role=13, form=13, hp=61)
        self.s["players"][1]["hp_width"] = 88
        self.s["players"][2] = dict(self.s["players"][1], character_id=11, gauge_full=1)
        self.m[37] = body(132, 190)
        self.use = tactics.Tactics(mission=True, last_spear=True)

    def choose(self):
        return [(a.seat, a.code, a.give) for a in self.use._ship_supplies(
            150, self.s, self.c, self.m, {1, 2}, True)]

    def test_only_drink_in_a_gap_and_never_throw_to_the_partner(self):
        pack(self.s["players"][2], (throw.WATER, 1))
        self.c[28] = dict(role=35, form=35, hp=350)
        self.s["boss"] = dict(name=throw.BOSSES[35], slot=1, hp_pixels=180)
        self.assertEqual(self.choose(), [(2, throw.WATER, False)])
        self.m[28]["world_x"] = 235
        self.assertFalse(self.choose())
        self.m[28]["world_y"] += 42
        self.assertTrue(self.choose())
        self.s["players"][2]["gauge_full"] = 2
        self.assertFalse(self.choose())
        self.s["players"][2]["gauge_full"] = 0
        self.c[36]["hp"] = 0
        self.assertFalse(self.choose())

    def test_first_player_can_heal_when_the_deck_is_clear(self):
        pack(self.s["players"][1], (tactics.WEILINGXIAN, 1))
        self.assertFalse(self.choose())
        self.s["enemies"] = []
        self.c[28]["hp"] = 0
        self.assertEqual(self.choose(), [(1, tactics.WEILINGXIAN, False)])
        self.c[36]["hp"] = 31
        self.assertFalse(self.choose())
        self.c[36]["hp"] = 28
        self.s["edge_attacks"] = [dict(slot=2)]
        self.assertFalse(self.choose())


class BridgeReserves(unittest.TestCase):
    def test_self_use_only_in_a_safe_gap_on_the_last_life(self):
        for i, who in ((1, 5), (2, 11)):
            s, c, m = scene(who=who, seat=i)
            s.update(chapter=3, chapter_signal=3, phase_byte=1, section_signal=4,
                     boss=dict(name=throw.BOSSES[32], slot=1, hp_pixels=320))
            c[28] = dict(role=32, form=32, hp=320)
            p = s["players"][i]
            pack(p, (throw.WATER, 1))
            p["gauge_full"] = 1
            use = tactics.Tactics(mission=True, last_spear=True)
            offer = lambda: list(use._fight_water(300, s, c, m, {i}, True))
            self.assertFalse(offer())
            use.bridge_refill = True
            bar = s.pop("boss")
            self.assertFalse(offer())
            s["boss"] = bar
            self.assertEqual([(q.code, q.seat, q.give) for q in offer()], [(throw.WATER, i, False)])
            for change in ({"gauge_full": 2}, {"lives_with_current": 2}, {"panel_closed": False}):
                orig = p.copy()
                p.update(change)
                self.assertFalse(offer())
                p.update(orig)
            m[35+i]["world_x"] = 235
            self.assertFalse(offer())
            m[35+i]["world_y"] += 44
            self.assertTrue(offer())
            c[28]["hp"] = 1
            self.assertFalse(offer())


class AxeHandoff(unittest.TestCase):
    def test_only_an_applied_dodge_may_continue_after_an_override(self):
        # A real Pang Tong contact. The player is already slipping below
        # the axe before the guard notices the off-screen wind-up.
        for seat in range(1, 5):
            for key in (RIGHT | DOWN, UP, 0, None):
                with self.subTest(seat=seat, actual=key):
                    s, c, m = scene(who=7, seat=seat)
                    s.update(chapter=5, chapter_signal=5, enemies=[], camera=dict(x=577, y=0),
                             boss=dict(name="徐晃", hp_pixels=438, slot=None))
                    c[28] = dict(role=39, form=39, hp=438)
                    m[28] = body(1151, 192, 8)
                    m[35+seat] = body(991, 201)
                    guard = reactions.Defense()
                    pilot = tactics.Tactics(mission=True)
                    self.assertEqual(guard.poll(1, s, c, m), {})
                    m[28]["mode"] = 3
                    requested = guard.poll(2, s, c, m)
                    self.assertEqual(requested, {seat: UP})
                    pilot.poll(2, s, c, m, guard, requested, {seat})
                    pilot.finish(2, (0,)*(seat-1) + (() if key is None else (key,)))
                    self.assertEqual(guard.poll(3, s, c, m), {seat: UP} if key == UP else {})


class LiveItems(unittest.TestCase):
    def start(self, code=throw.GOLD, who=11, seat=1, challenge=True, mission=False):
        self.s, self.c, self.m = scene(code, who, seat)
        self.seat = seat
        self.p = self.s["players"][seat]
        self.pilot = tactics.Tactics(challenge=challenge, mission=mission)
        self.guard = reactions.Defense(challenge=challenge)
        self.frame = 100
        self.managed = {seat}
        self.guarding = {}
        self.busy = set()
        self.protected = False
        if not challenge:
            self.s.update(chapter=1, chapter_signal=1)

    def tick(self, *, veto=False):
        moves = self.pilot.poll(self.frame, self.s, self.c, self.m, self.guard, self.guarding,
                                self.managed, busy=self.busy, protected=self.protected)
        self.assertTrue(set(moves) <= self.managed)
        pad = moves.get(self.seat, (0, ""))[0]
        self.pilot.finish(self.frame, (0,)*(self.seat-1)+(0 if veto else pad,))
        self.frame += 1
        return pad

    def test_final_throw_waits_for_both_attacks_even_if_one_bar_disappears(self):
        for seat in range(1, 5):
            with self.subTest(seat=seat):
                self.start(throw.GOLD, 9, seat=seat, challenge=False, mission=True)
                self.s.update(chapter=6, chapter_signal=6, phase_byte=8,
                              boss=dict(name="孙权", slot=1, hp_pixels=493))
                self.c[28].update(role=9, form=9, hp=493)
                self.c[29] = dict(role=22, form=22, hp=623)
                self.m[35+seat] = body(179, 190)
                self.m[28] = body(326, 188, 3)
                self.m[29] = body(41, 162, 3)
                self.s["enemies"][0].update(is_boss=True, center_x=326)

                def proposals():
                    return [v.code for v in self.pilot._options(100, self.s, self.c, self.m, {seat})]

                self.assertEqual(proposals(), [])
                self.m[29]["mode"] = 8
                self.assertIn(throw.GOLD, proposals())
                self.m[29] = body(41, 162, 3)
                self.c[29]["hp"] = 0
                self.assertIn(throw.GOLD, proposals())
                self.c[29]["hp"] = 623
                self.m[29] = body(317, 162, 3)
                self.assertIn(throw.GOLD, proposals())
                self.m[29] = body(41, 162, 3)
                self.s["phase_byte"] = 2
                self.assertIn(throw.GOLD, proposals())

    def test_full_squad_decision_keeps_all_unmanaged_pads(self):
        for i in range(1, 5):
            for code, who in [(throw.GOLD, 11), (throw.FIRE, 6), (throw.SMOKE, 5), (throw.LOTUS, 7)]:
                with self.subTest(seat=i, code=code):
                    self.start(code, who, i)
                    if code == throw.LOTUS:
                        gang(self.s, self.c, self.m)
                    squad = live_squad.Squad(challenge=True)
                    pads = (LEFT, RIGHT, A, B)
                    result = squad.decide(10, self.s, self.c, self.m, pads, seats={i})
                    self.assertEqual(result, pads[:i-1]+(D,)+pads[i:])
                    self.assertEqual(squad.tactics.events[0]["event"], "使用按键")
                    self.assertEqual(squad.decide(11, self.s, self.c, self.m, pads, seats=set()), pads)
                    self.assertFalse(squad.tactics.events)

    def test_one_owner_for_a_shared_target(self):
        self.start()
        for i in (2, 3, 4):
            self.c[35+i], self.m[35+i] = self.c[36].copy(), self.m[36].copy()
            self.s["players"][i] = self.p.copy()
        self.managed = {4, 1, 3, 2}
        self.assertEqual(self.tick(), D)
        self.assertEqual(set(self.pilot.moves), {1})
        self.assertEqual(self.tick(), 0)
        self.assertEqual(set(self.pilot.moves), {1})
        self.assertFalse(self.pilot.items.stats)

    def test_cross_seat_hit_check_and_flickering_hud(self):
        self.start(seat=4)
        self.assertEqual(self.tick(), D)
        self.s["players"].clear()
        self.assertEqual(self.tick(), 0)
        self.assertFalse(self.pilot.items.stats)
        self.s["players"][4] = self.p
        pack(self.p, (throw.GOLD, 2))
        self.assertEqual(self.tick(), 0)
        self.assertEqual(self.pilot.events[0]["event"], "库存确认")
        self.assertEqual(self.pilot.report()["inventory"], {"4P 金珠消耗": 1})
        self.c[28]["hp"] -= 6
        self.assertEqual(self.tick(), 0)
        self.assertEqual(self.pilot.events[0]["event"], "投后敌方减血")
        self.assertNotIn(4, self.pilot.moves)
        self.assertEqual(self.tick(), 0)
        self.assertFalse(self.pilot.events)

    def test_last_item_is_confirmed_only_by_a_readable_empty_bag(self):
        self.start(throw.SMOKE, 5)
        pack(self.p, (throw.SMOKE, 1))
        self.assertEqual(self.tick(), D)
        self.p["item_candidates"] = []
        self.assertIsNone(throw.bag(self.p))
        self.tick()
        self.assertFalse(self.pilot.items.stats)
        pack(self.p)
        self.assertEqual(throw.bag(self.p), {})
        self.tick()
        self.assertEqual(self.pilot.items.stats["1P 烟雾弹消耗"], 1)

    def test_real_pads_prevail_and_no_retry_after_failed_throw(self):
        self.start()
        self.assertEqual(self.tick(veto=True), D)
        self.assertIsNone(self.pilot.items.pending)
        self.assertFalse(self.pilot.events)
        self.assertEqual(self.tick(), D)
        self.assertEqual(set(self.tick() for _ in range(112)), {0})
        self.assertIsNone(self.pilot.items.pending)
        self.assertFalse(self.pilot.items.stats)

    def test_guard_breaks_wait_but_not_the_receipt(self):
        self.start(throw.FIRE, 6)
        self.assertEqual(self.tick(), D)
        self.guarding = {1: 0}
        self.assertEqual(self.tick(), 0)
        self.assertFalse(self.pilot.moves)
        pack(self.p, (throw.FIRE, 2))
        self.tick()
        self.assertEqual(self.pilot.items.stats["1P 火焰弹消耗"], 1)
        self.assertFalse(self.pilot.moves)

    def test_no_retroactive_hit_or_damage_after_transfer(self):
        for bad in ("handed_back", "form", "valid"):
            self.start(seat=4)
            self.assertEqual(self.tick(), D)
            self.c[28]["hp"] = 340
            self.tick()
            pack(self.p, (throw.GOLD, 2))
            self.tick()
            self.assertEqual([a["event"] for a in self.pilot.events], ["库存确认"])
            if bad == "handed_back":
                self.managed.clear()
            if bad == "form":
                self.c[28]["form"] = 32
            self.c[28]["hp"] = 334
            self.tick()
            self.assertEqual(bool(self.pilot.events), bad == "valid")
            if bad == "valid":
                self.assertEqual(self.pilot.events[0]["before"], 340)

    def test_stagger_window_only_for_a_three_burst_thrower(self):
        for who in (5, 6):
            self.start(throw.FIRE, who)
            self.assertEqual(self.tick(), D)
            pack(self.p, (throw.FIRE, 2))
            self.c[28]["hp"] -= 14
            self.m[28]["mode"] = 8
            self.tick()
            self.assertEqual(bool(self.pilot.moves), who == 6)
            for _ in range(45):
                self.tick()
            self.assertEqual(bool(self.pilot.moves), who == 6)
            self.tick()
            self.assertFalse(self.pilot.moves)

    def test_unconfirmed_drink_respects_the_retry_lock(self):
        self.start(throw.WATER)
        self.p.update(gauge_full=0)
        self.m[28]["world_x"] += 100
        self.assertEqual(self.tick(), D)
        self.assertEqual({self.tick() for _ in range(288)}, {0})
        self.assertEqual(self.tick(), D)

    def book(self, seat):
        self.start(throw.SUN, 11, seat, challenge=False, mission=True)
        self.s.update(chapter=3, chapter_signal=3, phase_byte=1, section_signal=4,
                      boss=dict(name="张郃", slot=1, hp_pixels=704))
        self.p.update(gauge_full=5, weapon_id_hint="0x0243")
        self.m[28].update(world_x=325, mode=6)
        self.c[28].update(role=32, form=32, hp=704)

    def test_keep_book_on_zhang_he_spin_even_with_full_gauge(self):
        for i in range(1, 5):
            self.book(i)
            self.assertNotEqual(self.tick(), D)
            self.assertIsNone(self.pilot.items.flight)
            self.assertIsNone(self.pilot.items.track)
            self.assertFalse(self.pilot.items.boosted)
            self.assertEqual({self.tick() for _ in range(212)}, {0})
        for key, value in (("gauge_full", 3), ("weapon_id_hint", "0x0244"), ("mode", 2),
                           ("world_x", 240), ("form", 31), ("hp", 234), ("vertical_offset", -10)):
            self.book(1)
            next(o for o in (self.p, self.m[28], self.c[28]) if key in o)[key] = value
            self.assertNotEqual(self.tick(), D)

    def test_no_target_or_controller_mismatch(self):
        for bad in ("not-managed", "foe", "dead", "face", "target", "height", "distance",
                    "turned", "transformed", "wrong-portrait", "not-on-foot", "in-air", "item",
                    "spare", "overlay", "frozen", "guard", "chain", "priority", "hud", "seal"):
            with self.subTest(bad=bad):
                self.start()
                if bad == "not-managed":
                    self.managed.clear()
                elif bad == "foe":
                    self.c[28]["hp"] = 0
                elif bad == "dead":
                    self.c[36]["hp"] = 0
                elif bad == "face":
                    self.p.update(sprite_index=777)
                elif bad == "target":
                    self.s.update(enemies=[])
                elif bad == "height":
                    self.m[28]["vertical_offset"] = -40
                elif bad == "distance":
                    self.m[28]["world_x"] = 433
                elif bad == "turned":
                    self.s["sprites"][0][5] = 1
                elif bad == "transformed":
                    self.c[36]["form"] = 32
                elif bad == "wrong-portrait":
                    self.p.update(character_id=2)
                elif bad == "not-on-foot":
                    self.m[36]["mode"] = 7
                elif bad == "in-air":
                    self.m[36]["vertical_offset"] = -16
                elif bad == "item":
                    self.p.update(hud_item_count=1)
                elif bad == "spare":
                    self.p.update(inventory_slot_count=2)
                elif bad == "overlay":
                    self.p.update(open_panel="armor")
                elif bad == "frozen":
                    self.s.update(pause_combat=True)
                elif bad == "guard":
                    self.guarding = {1: LEFT | C}
                elif bad == "chain":
                    self.busy = {1}
                elif bad == "priority":
                    self.protected = True
                elif bad == "hud":
                    self.p.update(panel_closed=False)
                elif bad == "seal":
                    pack(self.p, ("0x0230", 2))
                self.assertEqual(self.tick(), 0)
                self.assertFalse(self.pilot.moves)

    def test_golden_beads_narrow_and_three_lane_alignment(self):
        for who in range(18):
            self.start(who=who)
            self.m[28]["world_y"] -= 14
            expect = 0 if who % 9 in (5, 7) else D
            self.assertEqual(self.tick(), expect, who)

    def test_scholar_needs_live_riders_for_the_earlier_wheel(self):
        s, c, m = scene(throw.GOLD, who=5)
        s.update(chapter=4, phase_byte=0)
        p = s["players"][1]
        p.update(weapon_id_hint="0x0248", gauge_full=1)
        pack(p, (throw.GOLD, 2), (throw.LOTUS, 4))
        c[36]["hp"] = 39
        for k, dx in ((28, 269), (30, 310), (34, 340)):
            c[k] = dict(role=52, form=52, hp=93)
            m[k] = body(m[36]["world_x"] + dx, 190)
        self.assertEqual(tactics._fan_of_blades(s, c, m, True).slots, (28,))
        self.assertIsNone(tactics._fan_of_blades(s, c, m, False))
        for row, key, value in ((c[36], "hp", 49), (c[34], "hp", 0), (c[28], "role", 63),
                                (m[28], "world_x", 405), (p, "lives_with_current", 2)):
            old, row[key] = row[key], value
            self.assertIsNone(tactics._fan_of_blades(s, c, m, True), key)
            row[key] = old

    def test_lotus_waits_for_a_nearby_strike_on_every_seat(self):
        for seat in range(1, 5):
            for who in range(18):
                with self.subTest(seat=seat, portrait=who):
                    self.start(throw.LOTUS, who, seat, challenge=False, mission=True)
                    self.s.update(chapter=6, chapter_signal=6)
                    gang(self.s, self.c, self.m)
                    self.s["enemies"].append(dict(slot=4, center_x=224, lane_y=174))
                    self.c[31] = dict(role=48, form=48, hp=60)
                    self.m[31] = body(224, 190, 3)
                    self.assertEqual(self.tick(), UP)
                    self.assertFalse(self.pilot.items.pending)
                    # Movement by a different soldier does not clear the
                    # attack. Once its lane is clear, keep the scatter option.
                    self.m[31]["world_y"] += 44
                    self.assertEqual(self.tick(), D)

    def threat_before_throw(self):
        self.start(throw.LOTUS, 7, challenge=False, mission=True)
        self.s.update(chapter=6, chapter_signal=6)
        gang(self.s, self.c, self.m)
        self.s["enemies"].append(dict(slot=4, center_x=224, lane_y=174))
        self.c[31] = dict(role=48, form=48, hp=5)
        self.m[31] = body(224, 190, 3)
        self.assertEqual(self.tick(), UP)

    def test_lotus_checks_airborne_followup_before_the_throw(self):
        for i in range(1, 5):
            for role, height, dy, expected in ((48, -48, 29, UP), (48, -55, 29, D),
                                               (48, -48, 33, D), (59, -48, 29, D)):
                with self.subTest(seat=i, role=role, z=height, lane=dy):
                    self.start(throw.LOTUS, 7, i, challenge=False, mission=True)
                    self.s.update(chapter=6, chapter_signal=6)
                    gang(self.s, self.c, self.m)
                    self.s["enemies"].append(dict(slot=4, center_x=213, lane_y=174+dy))
                    self.c[31] = dict(role=role, form=role, hp=75)
                    self.m[31] = body(213, 190+dy, 3, height)
                    self.assertEqual(self.tick(), expected)
                    if expected == UP:
                        self.assertFalse(self.pilot.items.pending)
                        self.m[31] = body(153, 219, 3, -16)
                        self.assertEqual(self.tick(), UP)

    def test_lotus_follows_through_when_the_attacker_walks_again(self):
        self.threat_before_throw()
        self.m[31]["mode"] = 2
        self.m[36]["world_y"] = 174
        self.assertEqual(self.tick(), UP)
        self.m[36]["world_y"] = 162
        self.tick()
        self.assertFalse(self.pilot.sidesteps)

    def test_lotus_does_not_walk_forever_at_a_wall_or_override_a_guard(self):
        self.threat_before_throw()
        for _ in range(27):
            self.assertEqual(self.tick(), UP)
        for _ in range(12):
            self.assertEqual(self.tick(), 0)
        self.assertEqual(self.tick(), UP)
        self.guarding[1] = LEFT | C
        self.assertEqual(self.tick(), 0)
        self.assertFalse(self.pilot.sidesteps)
        self.threat_before_throw()
        self.tick(veto=True)
        self.assertFalse(self.pilot.sidesteps)
        self.threat_before_throw()
        self.busy.add(1)
        self.assertEqual(self.tick(), 0)
        self.assertFalse(self.pilot.sidesteps)

    def test_lotus_scatter_needs_the_third_target(self):
        for who in (3, 7, 12, 16):
            self.start(throw.LOTUS, who)
            gang(self.s, self.c, self.m)
            self.m[30].update(world_x=61, world_y=105)
            self.assertEqual(self.tick(), 0)
            self.m[30].update(world_x=154, world_y=179)
            self.assertEqual(self.tick(), D)
            self.assertIn("六向" if who % 9 == 7 else "八向", self.pilot.moves[1][1])

    def test_boss_lookup_uses_the_23_enemy_roles_and_the_right_slot(self):
        self.start()
        self.assertEqual(len(throw.BOSSES), 23)
        for role, name in throw.BOSSES.items():
            self.c[28].update(role=role, form=role)
            self.assertTrue(throw.targets(self.s, self.c, self.m, True)[28][1])
            self.s["boss"] = dict(name=throw.STORY_NAMES.get(role, name), slot=1)
            self.assertTrue(throw.targets(self.s, self.c, self.m, False)[28][1])
            self.s["boss"]["slot"] = 2
            self.assertFalse(throw.targets(self.s, self.c, self.m, False))
        self.c[28].update(role=9, form=5)
        self.assertFalse(throw.targets(self.s, self.c, self.m, True))
        self.c[28].update(role=64, form=64)
        self.assertFalse(throw.targets(self.s, self.c, self.m, True)[28][1])

    def test_lotus_rejects_airborne_groups_and_escort(self):
        self.start(throw.LOTUS, 7)
        gang(self.s, self.c, self.m)
        self.c[28].update(role=52, form=52)
        self.assertEqual(self.tick(), 0)
        self.c[28].update(role=59, form=59)
        for k in (28, 29, 30):
            self.m[k].update(mode=1, vertical_offset=-17)
        self.assertEqual(self.tick(), 0)
        self.m[28].update(mode=2, vertical_offset=0)
        self.assertEqual(self.tick(), D)

    def test_mission_preserves_single_targets_and_partners_melee(self):
        self.start(challenge=False, mission=True, seat=4)
        self.s.update(chapter=2, chapter_signal=2, phase_byte=2, section_signal=4)
        self.c[28].update(role=59, form=59)
        self.assertEqual(self.tick(), 0)
        self.s["enemies"].append(dict(slot=2))
        self.m[29] = body(305, 187)
        self.c[29] = self.c[28].copy()
        self.m[37] = body(296, 186)
        self.c[37] = dict(role=5, form=5, hp=56)
        self.assertEqual(self.tick(), 0)
        self.m[37]["world_y"] -= 55
        self.assertEqual(self.tick(), D)

    def test_dry_cue_required_before_smoke_or_fire(self):
        for code in (throw.FIRE, throw.SMOKE):
            for seat in range(1, 5):
                self.start(code, 6, seat)
                self.s["sprites"].append([117, 170, 32, 8, 0, 0, 0x60DC4E])
                self.assertEqual([self.tick() for _ in range(2)], [0, 0])
                self.s["sprites"].pop()
                self.assertEqual(self.tick(), 0)
                self.s.update(phase_byte=77)
                self.assertEqual(self.tick(), 0)

    def test_story_reserves_and_objectives(self):
        self.start(throw.FIRE, 6, challenge=False)
        gang(self.s, self.c, self.m)
        self.assertEqual(self.tick(), 0)
        for ch, phase, sec in [(1, 0, 3), (2, 4, 2), (2, 8, 2), (3, 0, 0), (3, 6, 1),
                               (3, 1, 4), (3, 5, 4)]:
            self.start(throw.LOTUS, 7, challenge=False)
            self.s.update(chapter=ch, phase_byte=phase, section_signal=sec, chapter_signal=ch)
            gang(self.s, self.c, self.m)
            self.assertEqual(self.tick(), 0)
            self.assertFalse(self.pilot.moves)

    def test_wheel_rereads_direction_selected_row_and_closed_hud(self):
        for i in range(1, 5):
            with self.subTest(seat=i):
                self.start(seat=i)
                self.m[28]["world_x"] = 331
                pack(self.p, ("0x0230", 1), (throw.GOLD, 2))
                self.assertEqual(self.tick(), C)
                self.s["pause_combat"] = True
                self.p.update(panel_closed=False, open_panel="items",
                              panel_slots=[dict(id=throw.GOLD, count=2, selected=False, direction=4)])
                self.assertEqual([self.tick() for _ in range(8)], [0]*8)
                self.assertEqual(self.tick(), LEFT)
                self.p["panel_slots"][0]["selected"] = True
                self.assertEqual([self.tick() for _ in range(4)], [0, 0, 0, C])
                self.s["pause_combat"] = False
                self.p.update(panel_closed=True, open_panel=None, panel_slots=[],
                              hud_item_id=throw.GOLD, hud_item_count=2, selected_slot=2)
                self.assertEqual([self.tick() for _ in range(5)], [0, 0, 0, 0, D])
                self.assertEqual(self.tick(), 0)

    def test_stale_menu_data_never_fires(self):
        for case in ("unknown", "other seat", "slot", "bag", "threat", "target", "gap",
                     "hp", "airborne", "new life", "wrong item", "same slot different enemy"):
            with self.subTest(case=case):
                self.start()
                self.m[28]["world_x"] = 331
                pack(self.p, ("0x0230", 1), (throw.GOLD, 2))
                self.assertEqual(self.tick(), C)
                self.s["pause_combat"] = True
                self.p.update(panel_closed=False, open_panel="items",
                              panel_slots=[dict(id=throw.GOLD, count=2, selected=True, direction=6)])
                if case == "unknown":
                    self.p["open_panel"] = "unknown"
                if case == "other seat":
                    self.managed = {2}
                if case == "slot":
                    self.p["panel_slots"].clear()
                if case == "bag":
                    pack(self.p, ("0x0230", 1), (throw.GOLD, 3))
                if case == "gap":
                    self.frame += 1
                if case == "hp":
                    self.c[36]["hp"] -= 4
                if case == "new life":
                    self.p["lives_with_current"] = 2
                for _ in range(9):
                    self.assertNotEqual(self.tick(), D)
                self.s["pause_combat"] = False
                self.p.update(panel_closed=True, open_panel=None, panel_slots=[])
                if case != "wrong item":
                    self.p.update(hud_item_id=throw.GOLD, hud_item_count=2, selected_slot=2)
                if case == "target":
                    self.s["enemies"].clear()
                if case == "same slot different enemy":
                    self.c[28].update(role=24, form=24)
                if case == "threat":
                    self.guarding = {1: RIGHT | C}
                if case == "airborne":
                    self.m[36]["vertical_offset"] = -20
                self.assertNotIn(D, [self.tick() for _ in range(5)])
                self.assertIsNone(self.pilot.items.pending)

    def down(self, water=1, seat=1, *, who=11, recruit=True):
        self.start(who=who, seat=seat, challenge=False, mission=True)
        if recruit:
            self.pilot = tactics.Tactics(mission=True, recruit_zhang_he=True)
        self.s.update(chapter=3, chapter_signal=3, phase_byte=1, section_signal=4,
                      prompt="dialogue", pause_combat=True,
                      boss=dict(name="张郃", slot=1, hp_pixels=0, pose_hint="down"))
        self.c[28].update(role=32, form=32, hp=1)
        self.m[28].update(world_x=258, mode=1)
        pack(self.p, (throw.WATER, water), ("0x0225", 1))

    def test_declined_water_dodges_a_distant_charge_only_after_dialogue(self):
        self.down(seat=2, recruit=False)
        self.c[29] = dict(role=41, form=41, hp=520)
        self.m[29] = body(466, 187)
        self.tick()
        self.s.update(prompt=None, pause_combat=False)
        self.assertEqual(self.tick(), 0)
        self.pilot.offer.dialogue = self.frame-2
        self.m[29]["world_x"] = 278
        self.assertEqual(self.tick(), 0)  # close enough to use the spear
        self.m[29]["world_x"] = 466
        self.guarding = {2: RIGHT | C}
        self.assertEqual(self.tick(), 0)
        self.guarding.clear()
        self.assertEqual(self.tick(), UP)
        self.m[37]["world_y"] = 161
        self.assertEqual(self.tick(), UP)
        self.m[37]["world_y"] = 142
        self.assertEqual(self.tick(), 0)
        self.assertIsNone(self.pilot.offer.sent)
        self.assertEqual(throw.bag(self.p)[throw.WATER], 1)
        self.s.update(phase_byte=2)
        self.tick()
        self.assertFalse(self.pilot.offer.dodge)

    def test_declined_water_never_moves_a_teammate_or_unconfirmed_target(self):
        for who, role, friend, offset in ((5, 41, 0, 5), (11, 29, 0, 5),
                                         (11, 41, 16, 5), (11, 41, 0, 55)):
            with self.subTest(who=who, role=role, friend=friend, offset=offset):
                self.down(seat=2, who=who, recruit=False)
                self.tick()
                self.pilot.offer.dialogue = self.frame-1
                self.s.update(prompt=None, pause_combat=False)
                self.c[29] = dict(role=role, form=role, hp=520)
                self.c[36] = dict(role=5, form=5, hp=friend)
                self.m[29] = body(466, 190-offset)
                self.assertEqual(self.tick(), 0)
                self.assertFalse(self.pilot.offer.dodge)

    def test_solo_keeps_water_for_survival(self):
        for portrait in range(18):
            for bottles in (1, 2):
                with self.subTest(portrait=portrait, bottles=bottles):
                    self.down(water=bottles, who=portrait, recruit=False)
                    self.assertEqual(self.tick(), 0)
                    self.s.update(prompt=None, pause_combat=False)
                    for _ in range(6):
                        pad = self.tick()
                        self.assertNotEqual(pad & (B | C), B | C)
                        self.assertFalse(pad & D)
                    self.assertIsNone(self.pilot.offer.sent)
                    self.assertIsNone(self.pilot.items.active)
                    self.assertEqual(throw.bag(self.p)[throw.WATER], bottles)

    def test_offer_once_only_with_confirmed_single_bottle(self):
        for i in range(1, 5):
            self.down(seat=i)
            self.assertEqual(self.tick(), A)
            self.s.update(prompt=None, pause_combat=False)
            self.assertEqual(self.tick(), B | C)
            pack(self.p, ("0x0225", 1))
            self.assertEqual(self.tick(), 0)
            self.c[28]["hp"] = 234
            self.assertEqual(self.tick(), 0)
            self.assertEqual(self.pilot.offer.accepted, self.frame-1)
            self.assertEqual(self.pilot.items.stats[f"{i}P 神龙古水交出"], 1)
            self.c[28]["hp"] = 1
            pack(self.p, (throw.WATER, 1))
            self.assertEqual(self.tick(), 0)

    def test_distant_donor_runs_then_rechecks_facing_and_stock(self):
        self.down(seat=3)
        self.m[28]["world_x"] = 343
        self.assertEqual(self.tick(), A)
        self.s.update(prompt=None, pause_combat=False)
        self.assertEqual([self.tick() for _ in range(7)], [RIGHT]*3 + [0]*3 + [RIGHT])
        self.m[38]["world_x"] = 230
        self.assertEqual(self.tick(), B | C)
        self.assertEqual(self.tick(), 0)

    def test_only_the_confirmed_lone_donor_can_intercept(self):
        for case in ("ok", "changed", "teammate", "veto", "hurt", "pike", "switched"):
            self.down(seat=2)
            self.m[37]["world_x"] = 177
            self.c[37]["hp"] = 7
            self.p.update(gauge_full=1, weapon_id_hint="0x0243")
            self.tick()
            self.s.update(prompt=None, pause_combat=False)
            self.assertEqual(self.tick(), B | C)
            pack(self.p, ("0x0225", 1))
            self.m[28]["mode"] = 2
            self.c[28]["hp"] = 234
            self.s.update(prompt="dialogue", pause_combat=True)
            self.tick()
            self.s.update(prompt=None, pause_combat=False)
            self.assertEqual(self.tick(), LEFT)
            self.tick(veto=case == "veto")
            if case == "changed":
                self.c[28]["hp"] -= 1
            if case == "teammate":
                self.c[36] = dict(role=5, form=5, hp=1)
            if case == "hurt":
                self.c[37]["hp"] -= 1
            if case == "pike":
                self.p["weapon_id_hint"] = "0x0244"
            if case == "switched":
                self.managed.clear()
            self.tick()
            self.tick()
            self.assertEqual(self.tick(), RIGHT | B if case == "ok" else 0)
            self.assertFalse(self.tick() & B)

    def test_no_offer_without_dialogue_or_with_two_bottles(self):
        for case in ("two", "dialogue", "standing", "distance", "approach", "attack", "hp", "elsewhere"):
            self.down(water=2 if case == "two" else 1)
            if case != "dialogue":
                self.tick()
            self.s.update(prompt=None, pause_combat=False)
            if case == "standing":
                self.m[28]["mode"] = 2
            if case == "distance":
                self.m[28]["world_x"] = 366
            if case == "approach":
                self.m[28]["world_x"] = 34
            if case == "attack":
                self.guarding = {1: RIGHT | C}
            if case == "hp":
                self.c[28]["hp"] = 2
            if case == "elsewhere":
                self.s["phase_byte"] = 5
            self.assertEqual(self.tick(), 0)
            self.assertIsNone(self.pilot.offer.sent)

    def _well_pair(self):
        self.start(who=11, seat=2, challenge=False, mission=True)
        self.managed.add(1)
        one = self.s["players"][1] = dict(self.p, character_id=5)
        self.c[36] = dict(role=5, form=5, hp=48)
        self.m[36] = body(238, 188)
        self.s.update(chapter=3, chapter_signal=3, phase_byte=5, section_signal=4,
                      enemies=[], chests=[])
        self.p.update(gauge_full=0, weapon_id_hint="0x0243")
        pack(one, (throw.WATER, 1))
        pack(self.p, (throw.WATER, 1))

    def _exit_tick(self, **opts):
        moves = self.pilot.poll(self.frame, self.s, self.c, self.m, self.guard, self.guarding,
                                self.managed, well_exit=True, **opts)
        keys = tuple(moves.get(i, (0, ""))[0] for i in (1, 2))
        self.pilot.finish(self.frame, keys)
        self.frame += 1
        return keys

    def test_well_drink_only_the_spare_before_leaving(self):
        self._well_pair()
        self.assertEqual(self.tick(), 0)
        self.assertEqual(self._exit_tick(), (0, D))
        self.assertFalse(self.pilot.items.pending.aim.give)
        self.assertEqual(self._exit_tick(), (0, 0))
        pack(self.p)
        self.p.update(gauge_full=5)
        self.assertEqual(self._exit_tick(), (0, 0))
        self.assertEqual(self.pilot.items.stats["2P 神龙古水消耗"], 1)
        self.assertEqual(throw.bag(self.s["players"][1])[throw.WATER], 1)

    def test_well_drink_declines_unsafe_or_unconfirmed_bottles(self):
        for case in ("missing", "stack", "gauge", "other", "danger", "recruit", "prompt",
                     "unverified", "chest", "menu", "protected", "hurt"):
            with self.subTest(case=case):
                self._well_pair()
                if case == "missing":
                    pack(self.s["players"][1])
                if case == "stack":
                    pack(self.p, (throw.WATER, 2))
                if case == "gauge":
                    self.p["gauge_full"] = 1
                if case == "other":
                    self.p["weapon_id_hint"] = None
                if case == "danger":
                    self.s["enemies"] = [dict(slot=1)]
                if case == "recruit":
                    self.pilot.recruit_zhang_he = True
                if case == "prompt":
                    self.s["prompt"] = "dialogue"
                if case == "unverified":
                    self.p["inventory_slot_count"] = 2
                if case == "chest":
                    self.s["chests"] = [dict(source="stream_3")]
                if case == "menu":
                    self.s["players"][1]["open_panel"] = "items"
                if case == "hurt":
                    self.tick()
                    self.c[37]["hp"] -= 1
                self.assertEqual(self._exit_tick(protected=case == "protected"), (0, 0))
                self.assertIsNone(self.pilot.items.active)
                self.assertIsNone(self.pilot.items.pending)

    def test_zero_meter_and_safe_lane_for_self_drink(self):
        self.start(throw.WATER)
        self.p.update(gauge_full=0)
        self.assertEqual(self.tick(), 0)
        self.m[28]["world_x"] += 100
        self.assertEqual(self.tick(), D)
        self.assertFalse(self.pilot.items.pending.aim.give)

    def test_no_fire_or_smoke_for_a_slot_underwater(self):
        for code in (throw.FIRE, throw.SMOKE):
            self.start(who=5)
            self.s.update(chapter=3, phase_byte=5, section_signal=4, enemies=[])
            self.c[37] = dict(hp=80, role=13, form=13)
            pack(self.p, (code, 1), *((f"0x02{i:02X}", 1) for i in range(0x30, 0x36)))
            self.assertIsNone(live_well.Supplies().poll(30, self.s, self.c, self.m, {}, after_drift=True))


if __name__ == "__main__":
    unittest.main()
