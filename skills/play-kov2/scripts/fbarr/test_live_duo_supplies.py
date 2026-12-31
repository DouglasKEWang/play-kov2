"""M204 cooperative pickup, deployment and bridge regressions."""
import unittest

if __package__:
    from . import live_duo_supplies as supplies, live_items as items, live_tactics, live_throw
    from .live_combo import Relay
    from .test_live_tactics import body, pack, scene
    from .pgm import A, UP
else:
    import live_duo_supplies as supplies
    import live_items as items
    import live_tactics
    import live_throw
    from live_combo import Relay
    from test_live_tactics import body, pack, scene
    from pgm import A, UP


def drop(kind, code=None, x=280, y=173, heal=None):
    return dict(kind=kind, item_id=code, center_x=x, lane_y=y, observed_heal_pixels=heal)


class Pair(unittest.TestCase):
    def setUp(self):
        self.s, self.c, self.m = scene(who=5)
        self.s.update(chapter=3, chapter_signal=3, phase_byte=1, section_signal=7, enemies=[], effects={})
        self.heroes = self.s["players"]
        z, c, m = scene(seat=2)
        self.heroes[2] = z["players"][2]
        self.c[37], self.m[37] = c[37], m[37]
        for i, hp in ((1, 14), (2, 1)):
            self.heroes[i].update(hp_pixels=hp, hp_width=88, equipment_slot_count=0, equipment_candidates=[])
            self.c[i+35]["hp"] = hp
        self.s["drops"] = [drop("inventory", items.FIRE), drop("food", heal=24)]
        self.policy = supplies.Supplies()

    def poll(self, frame):
        return self.policy.poll(frame, self.s, self.c, self.m, busy=False)

    def test_turtle_herb_goes_to_the_feeder_once_without_displacing_a_priority_pickup(self):
        one, two = self.heroes[1], self.heroes[2]
        one.update(character_id=5, weapon_id_hint="0x0248", center_x=100, lane_y=173)
        two.update(character_id=11, weapon_id_hint="0x0242", center_x=280, lane_y=173)
        self.s.update(chapter=2, phase_byte=5)
        herb = drop("inventory", items.HERB)
        pack(one, (items.WATER, 1))
        pack(two, (items.FIRE, 2))
        self.assertEqual(items.allocate(self.heroes, [herb], []), {2: herb})

        def filtered(orders, free=None):
            self.policy.filter(40, self.s, free if free is not None else self.heroes, orders)
            return orders

        self.assertEqual(filtered({2: herb}), {1: herb})
        self.assertEqual(filtered({1: herb, 2: dict(herb, center_x=125)}), {1: herb})
        two["center_x"] = 320
        self.assertEqual(filtered({2: herb}, {2: two}), {2: herb})
        self.assertFalse(items.pickup(two, herb, 1) & A)
        two["center_x"] = 280
        self.assertEqual(filtered({2: herb}, {2: two}), {})
        for other in (drop("inventory", items.CAO_REN_SEAL), drop("inventory", items.WATER),
                      drop("food", heal=24)):
            self.assertEqual(filtered({1: other, 2: herb}), {1: other})
        pack(one, (items.HERB, 1))
        self.assertEqual(filtered({1: herb}), {})
        self.assertEqual(filtered({2: herb}), {})
        one["inventory_slot_count"] = 2
        self.assertEqual(filtered({2: herb}), {})
        pack(one, *((f"0x02{i:02X}", 1) for i in range(0x22, 0x2A)))
        self.assertEqual(filtered({2: herb}), {})

    def test_herb_reservation_does_not_redirect_other_parties_or_the_turtle_throw(self):
        one, two = self.heroes[1], self.heroes[2]
        one.update(character_id=5, weapon_id_hint="0x024C")
        two.update(character_id=11)
        herb = drop("inventory", items.HERB)
        for chapter, hero, hand, held in ((5, 5, "0x024C", items.WATER),
                                         (2, 6, "0x024E", items.WATER),
                                         (4, 5, "0x0262", items.WATER),
                                         (4, 5, "0x024C", "0x0262")):
            with self.subTest(chapter=chapter, hero=hero, hand=hand, held=held):
                self.s.update(chapter=chapter, phase_byte=2)
                one.update(character_id=hero, weapon_id_hint=hand)
                pack(one, (held, 1))
                orders = {2: herb}
                self.policy.filter(45, self.s, self.heroes, orders)
                self.assertEqual(orders, {2: herb})

    def test_keep_last_slot_for_river_water_only_if_the_fan_has_water_troops(self):
        self.s.update(chapter=6, phase_byte=4, section_signal=3)
        one, two = self.heroes[1], self.heroes[2]
        one["weapon_id_hint"], two["weapon_id_hint"] = "0x024D", "0x0243"
        troops = "0x0223"
        slots = [(code, 1) for code in ("0x0225", "0x022C", "0x022D", "0x0215",
                                        "0x0213", "0x022B", "0x022A")]
        pack(one, (troops, 2))

        def allowed(take=troops):
            orders = {2: drop("inventory", take)}
            self.policy.filter(50, self.s, self.heroes, orders)
            return 2 in orders

        pack(two, *slots)
        self.assertFalse(allowed())
        self.assertTrue(allowed(items.WATER))
        self.s["section_signal"] = 4
        self.assertTrue(allowed())
        self.s["section_signal"] = 3
        pack(two, *slots[:-1])
        self.assertTrue(allowed())
        pack(two, *slots[:-1], (troops, 1))
        self.assertTrue(allowed())
        pack(two, *slots)
        pack(one, (items.FIRE, 1))
        self.assertTrue(allowed())

    def test_no_recovery_of_an_old_weapon_or_race_for_crane_meal(self):
        one = self.heroes[1]
        one.update(character_id=5, weapon_id_hint="0x0262")
        pack(one, (items.WATER, 1))
        food = drop("food", heal=34)
        self.s.update(chapter=6, phase_byte=2, drops=[
            drop("weapon", "0x024C"), drop("inventory", "0x024D"),
            dict(food, source="crane_approach"), food])
        self.assertEqual(self.policy.wanted(self.s, {1: one}), [food])
        one["weapon_id_hint"] = "0x024C"
        self.assertEqual(self.policy.wanted(self.s, {1: one}), self.s["drops"][1::2])
        pack(one, ("0x0248", 1))
        self.assertEqual(self.policy.wanted(self.s, {1: one}), [food])

    def test_freed_fan_slot_goes_to_water_not_an_extra_stack_of_bombs(self):
        one, two = self.heroes[1], self.heroes[2]
        one.update(character_id=5, weapon_id_hint="0x0262")
        slots = [(code, 1) for code in ("0x0225", "0x022C", "0x022D", "0x0215",
                                        "0x0213", "0x021E", "0x022A")]
        pack(one, *slots)
        pack(two, *slots, (items.FIRE, 3))
        fire = drop("inventory", items.FIRE)
        water = drop("inventory", items.WATER)
        self.assertEqual(items.allocate(self.heroes, [fire], []), {2: fire})
        self.assertEqual(items.allocate(self.heroes, [fire, water], []), {1: water, 2: fire})
        self.assertTrue(items.capacity(one, "0x022C"))
        self.assertFalse(items.capacity(one, "0x0212"))

    def test_health_before_fire_even_with_delayed_hud(self):
        self.assertEqual(items.allocate(self.heroes, self.s["drops"], [])[2]["kind"], "food")
        self.heroes[2]["hp_pixels"] = 38
        keys, note = self.poll(1)
        self.assertEqual(keys[0], 0)
        self.assertTrue(keys[1])
        self.assertIn("2P", note)
        self.m[37].update(world_x=280, world_y=189)
        self.assertEqual(self.poll(2)[0], (0, 0))
        self.assertEqual(self.poll(3)[0], (0, A))
        self.assertEqual(self.poll(4)[0], (0, 0))
        self.s["boss"] = {"name": "张郃"}
        self.assertIsNone(self.poll(5))

    def test_do_not_pick_through_a_hidden_sprite_or_compete_for_a_seal(self):
        self.m[37].update(world_x=280, world_y=189)
        self.assertEqual(self.poll(10)[0], (0, 0))
        self.s["drops"] = []
        self.assertEqual(self.poll(11)[0], (0, 0))
        self.s["drops"] = [drop("inventory", items.CAO_REN_SEAL)]
        self.assertIsNone(self.poll(12))
        self.s["drops"] = [drop("food", heal=20)]
        self.s.update(timer_hint=2)
        self.assertIsNone(self.poll(13))

    def test_ordinary_floor_armor_yields_to_a_weapon_puzzle_and_real_attacks(self):
        self.s.update(chapter=5, phase_byte=0)
        self.s["drops"] = [drop("equipment", "0x026B"), drop("inventory", live_throw.GOLD)]
        self.assertIn("2P 取明光铠", self.poll(1)[1])
        self.s["hit_lanes"] = [1]
        self.assertIsNone(self.poll(2))
        self.s.update(hit_lanes=[], phase_byte=8)
        self.assertIsNone(self.poll(3))
        self.s.update(phase_byte=0)
        self.s["drops"].append(drop("weapon", "0x024D"))
        self.assertIsNone(self.poll(4))

    def test_two_rice_balls_at_bowangpo_stay_with_the_parallel_collector(self):
        self.s.update(chapter=1, phase_byte=0)
        self.s["drops"] = [drop("equipment", "0x026A", x=149), drop("rice_ball", x=146, heal=16),
                           drop("rice_ball", x=258, heal=16)]
        self.assertIsNone(self.poll(42))
        self.assertEqual(set(items.allocate(self.heroes, self.s["drops"], [], powder=True)), {1, 2})
        self.s["drops"] = self.s["drops"][:1]
        self.assertIn("锁子甲", self.poll(43)[1])

    def test_fire_changes_a_sidegrade_and_keeps_existing_protection(self):
        for p in self.heroes.values():
            p.update(equipment_slot_count=1,
                     equipment_candidates=[dict(slot=1, id="0x0275", count=1)])
        self.s.update(chapter=2, phase_byte=5, xinye_fire=True)
        self.s["drops"] = [drop("equipment", "0x026F")]
        self.assertIsNone(self.poll(1))
        self.s.update(xinye_fire=False)
        self.assertIn("蛮王藤甲", self.poll(2)[1])

    def test_writ_checks_seals_and_not_just_low_health(self):
        self.s["drops"] = [drop("seal_refill")]
        self.assertIsNone(self.poll(1))
        pack(self.heroes[1], (items.CAO_REN_SEAL, 1))
        self.assertIn("1P", self.poll(2)[1])

    def test_writ_also_values_active_orders_outside_the_first_story_party(self):
        for code in ("0x022F", "0x0235", "0x0236", "0x0238"):
            with self.subTest(code=code):
                self.policy = supplies.Supplies()
                self.s["drops"] = [drop("seal_refill")]
                pack(self.heroes[1], (code, 1), (items.CAO_REN_SEAL, 1))
                pack(self.heroes[2], (items.XIAHOU_SEAL, 1))
                self.assertIn("1P", self.poll(1)[1])

    def test_jewel_cannot_pin_either_player(self):
        for x in (2, 447):
            self.assertFalse(items.allocate(self.heroes, [drop("score", x=x)], []))
        gem = drop("score", x=52)
        for f in range(60):
            self.policy.observe(f, self.s)
            order = {1: dict(gem, sprite_index=f)}
            self.policy.filter(f, self.s, self.heroes, order)
        self.assertFalse(order)
        self.s.update(phase_byte=2)
        self.policy.observe(60, self.s)
        order = {1: gem}
        self.policy.filter(60, self.s, self.heroes, order)
        self.assertTrue(order)

    def test_skip_excess_beads_not_a_bottle(self):
        self.s["drops"] = [drop("inventory", live_throw.GOLD), drop("inventory", items.WATER)]
        self.assertEqual(self.policy.wanted(self.s, self.heroes), self.s["drops"][1:])

    def test_bridge_retains_real_healing_armor_and_writ_before_leaving(self):
        lamp, gem = drop("inventory", "0x021F"), drop("score")
        rewards = [drop("food", heal=38), drop("equipment", "0x026F"), drop("seal_refill")]
        self.s.update(chapter=6, chapter_signal=6, phase_byte=0, section_signal=2,
                      timer_hint=8, drops=[lamp, gem, *rewards])
        self.assertEqual(self.policy.wanted(self.s, self.heroes), rewards)
        self.assertIn("2P 低血量", self.poll(1)[1])
        self.s["drops"] = [lamp, gem, *rewards[1:]]
        # Let the ten-frame blink allowance expire between pickups.
        self.assertIn("蛮王藤甲", self.poll(12)[1])
        pack(self.heroes[1], (items.CAO_REN_SEAL, 1))
        self.s["drops"] = [lamp, gem, rewards[-1]]
        self.assertIn("1P 取军令状", self.poll(23)[1])
        self.s["drops"] = [lamp, gem]
        self.assertFalse(self.policy.wanted(self.s, self.heroes))
        self.assertIsNone(self.poll(34))
        for change in (dict(timer_hint=9), dict(timer_hint=None), dict(phase_byte=4),
                       dict(section_signal=1), dict(boss={"name": "孟优"}), dict(second_boss={"name": "孟获"})):
            self.assertEqual(self.policy.wanted(dict(self.s, **change), self.heroes), [lamp, gem])

    def test_unreachable_lamp_cannot_pin_the_spear_when_timer_is_unreadable(self):
        self.s.update(chapter=6, phase_byte=0, section_signal=2, timer_hint=None)
        for f in range(65):
            self.policy.observe(f, self.s)
            self.s["camera"] = {"x": f % 6, "y": 0}
            lamp = drop("inventory", "0x021F", x=200 - f % 6)
            order = {2: dict(lamp, sprite_index=f)}
            self.policy.filter(f, self.s, self.heroes, order)
        self.assertFalse(order)
        for obj in (dict(lamp, center_x=100), dict(lamp, item_id=items.WATER), drop("food", heal=38)):
            order = {2: obj}
            self.policy.filter(65, self.s, self.heroes, order)
            self.assertEqual(order, {2: obj})

    def test_zhang_he_attack_needs_both_partners_and_a_real_spin(self):
        self.s.update(section_signal=4, boss=dict(slot=1, name="张郃", hp_pixels=704),
                      enemies=[dict(slot=1, is_boss=True, center_x=180)])
        self.c[28].update(role=32, form=32, hp=704)
        self.m[28] = body(280, 189, mode=6)
        self.heroes[2].update(weapon_id_hint="0x0243")
        for key, value in (("second_boss", {"name": "孟获"}), ("pause_combat", True)):
            self.assertIsNone(Relay().bridge(3, dict(self.s, **{key: value}), self.c, self.m))
        self.assertIsNone(Relay().bridge(3, self.s, self.c, self.m | {28: body(280, 189)}))
        self.assertEqual(Relay().bridge(3, self.s, self.c, self.m), (UP, 0))


class Throw(unittest.TestCase):
    def test_no_infantry_wheel_while_meng_you_is_out_of_view(self):
        s, c, m = scene(seat=2)
        s.update(chapter=6, chapter_signal=6, phase_byte=0, section_signal=2,
                 boss=dict(name="孟优", slot=None, hp_pixels=60, hp_width=704))
        p = s["players"][2]
        pack(p, (live_throw.FIRE, 1), (live_throw.GOLD, 6), (live_throw.SMOKE, 2),
             (live_throw.LOTUS, 1), ("0x0215", 1), ("0x0226", 1))
        c[28].update(role=45, form=45, hp=60)
        m[28] = body(-50, 237, 3)
        c[30], m[30] = dict(role=48, form=48, hp=75), body(327, 190)
        s["enemies"][0].update(slot=3, center_x=327)
        t = live_tactics.Tactics(mission=True)

        def beads():
            return [a.slots for a in t._options(10, s, c, m, {2}) if a.code == live_throw.GOLD]

        self.assertFalse(beads())
        c[28].update(role=42, form=42, hp=704)
        self.assertFalse(beads())
        c[28]["hp"] = 0
        self.assertEqual(beads(), [(30,)])
        c[28]["hp"] = 60
        s["phase_byte"] = 4
        self.assertEqual(beads(), [(30,)])
        s["phase_byte"] = 0
        pack(p, (live_throw.GOLD, 6))
        self.assertEqual(beads(), [(30,)])

    def test_clean_spare_shot_at_infantry_and_no_shot_through_partner(self):
        for seat in range(1, 5):
            for code in (live_throw.GOLD, live_throw.FIRE):
                s, c, m = scene(code, seat=seat)
                s.update(chapter=5, chapter_signal=7, phase_byte=3, section_signal=5)
                c[28].update(role=59, form=59, hp=48, fire64=64)
                t = live_tactics.Tactics(mission=True)
                t.items.terrain[seat] = dict(ripple_frames=0, terrain="unknown")

                def options():
                    return [a.code for a in t._options(10, s, c, m, {seat})]

                self.assertIn(code, options())
                other = 36 if seat != 1 else 37
                c[other], m[other] = dict(role=5, form=5, hp=40), body(255, 189)
                self.assertNotIn(code, options())
                del c[other]
                pack(s["players"][seat], (code, 1))
                self.assertNotIn(code, options())
