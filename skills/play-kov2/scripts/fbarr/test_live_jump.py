"""Independent seat, resource and in-flight safety checks for evasion."""
import unittest
from types import SimpleNamespace

if __package__:
    from . import live_jump as jump
    from .pgm import A
else:
    import live_jump as jump
    from pgm import A


CART = (284, 118, 288, 73, 8, 1, 0x781E31)


class EvasionTests(unittest.TestCase):
    def setUp(self):
        self.ev = jump.Evasion()
        self.f = 0
        self.s = dict(chapter=1, camera=dict(x=0, y=0), players={}, sprites=[CART])
        self.guard = SimpleNamespace(reasons={}, bursting=set(), air=SimpleNamespace(reasons={}))
        self.combat, self.motion = {}, {}
        self.seat(1, 13)

    def seat(self, i, role, gear=()):
        self.s["players"][i] = dict(character_id=jump.PLAYER_ROLES.index(role),
                                    position_valid=True, hp_pixels=56, equipment_candidates=gear)
        self.combat[i+35] = dict(role=role, form=role, hp=80)
        self.motion[i+35] = dict(mode=2, world_x=200, world_y=180, vertical_offset=0)
        self.guard.reasons[i] = "冲车"

    def step(self, z=0, *, managed=(1,), eligible=(1,), execute=None, guarding=None):
        self.motion[36]["vertical_offset"] = z
        requests = self.ev.poll(self.f, self.s, self.combat, self.motion,
                                managed=managed, eligible=eligible, guard=self.guard, guarding=guarding)
        actions = {i: v[0] for i, v in requests.items()}
        if execute is None:
            execute = tuple(actions.get(i, 0) for i in range(1, 5))
        self.ev.finish(execute)
        self.f += 1
        return actions

    def warm(self, seats=(1,), keys=(0,)*6):
        for key in keys:
            self.assertEqual(self.step(managed=seats, eligible=(), execute=(key,)*4), {})

    def test_surrounded_last_spear_needs_three_enemies_and_a_real_attack(self):
        for seat in range(1, 5):
            for change in ("ready", "normal", "ally", "missing", "meter", "critical", "back", "boss", "idle"):
                with self.subTest(seat=seat, change=change):
                    self.setUp()
                    self.s.update(chapter=5, chapter_signal=7, phase_byte=0, sprites=[], players={})
                    self.combat.clear()
                    self.seat(seat, 13)
                    self.guard.reasons.clear()
                    self.s["players"][seat].update(lives_with_current=1, weapon_id_hint="0x0243",
                                                   gauge_full=int(change == "meter"))
                    self.combat[35+seat]["hp"] = 8 if change == "critical" else 24
                    self.warm((seat,))
                    self.s["enemies"] = [dict(slot=x) for x in (1, 2, 3)]
                    for j, dx in enumerate((15, 22, -90), 28):
                        self.combat[j] = dict(role=53, hp=80)
                        self.motion[j] = dict(world_x=200+dx, world_y=181, vertical_offset=0,
                                              mode=3 if j == 28 and change != "idle" else 2)
                    if change == "ally":
                        self.combat[36 if seat != 1 else 37] = dict(hp=1)
                    if change == "missing":
                        self.s["enemies"][1]["slot"] = 1
                    if change == "back":
                        self.motion[30]["world_x"] = 300
                    if change == "boss":
                        self.s["boss"] = dict(slot=3)
                    moves = self.ev.poll(self.f, self.s, self.combat, self.motion, managed={seat},
                                         eligible={seat}, guard=self.guard, cover=change != "normal")
                    self.assertEqual(moves.get(seat, (0,))[0] == (A | jump.B), change == "ready")
                    if change == "ready":
                        self.assertNotIn(seat, self.ev.active)
                        self.ev.finish(tuple(A | jump.B if i == seat else 0 for i in range(1, 5)))
                        self.f += 1
                        self.assertEqual(self.step(managed={seat}, eligible={seat}), {})

    def test_independent_slots_and_worn_armor(self):
        cloud = dict(slot=1, id="0x0276", count=1)
        self.seat(2, 2)
        self.seat(3, 5, [cloud])
        self.seat(4, 6)
        all_seats = (1, 2, 3, 4)
        self.warm(all_seats)
        self.assertEqual(self.step(managed=all_seats, eligible=all_seats),
                         {1: jump.B, 3: jump.B, 4: jump.B})
        self.motion[39]["vertical_offset"] = -8
        self.assertEqual(self.step(-8, managed=(1, 2, 4), eligible=(2, 3, 4)), {4: 0})
        self.assertEqual(self.ev.active, {4})

    def test_all_five_natural_jumpers_and_ordinary_zhao_yun(self):
        for role in jump.PLAYER_ROLES:
            with self.subTest(role=role):
                self.ev = jump.Evasion()
                self.seat(1, role)
                self.warm()
                expected = {1: jump.B} if role in (4, 6, 13, 15, 17) else {}
                self.assertEqual(self.step(), expected)

    def test_unknown_or_carried_equipment_is_not_worn(self):
        cloud = dict(slot=1, id="0x0276", count=1)
        self.warm()
        for gear in ([dict(cloud, slot=2)], [dict(cloud, count=0)], [cloud, cloud]):
            self.seat(1, 2, gear)
            self.assertEqual(self.step(), {})
        self.seat(1, 13)
        self.combat[36]["form"] = 59
        self.assertEqual(self.step(), {})

    def test_reversal_waits_for_executed_release(self):
        self.warm(keys=[jump.LEFT]*7 + [jump.RIGHT]*7)
        for _ in range(6):
            self.assertEqual(self.step(), {1: 0})
        self.assertEqual(self.step(), {1: jump.B})
        self.assertEqual(self.ev.stats["takeoff"], 0)
        self.assertEqual(self.ev.stats["release"], 6)

    def test_short_spear_reversal_does_not_turn_a_cart_jump_into_a_meter_skill(self):
        for left, right in ((jump.LEFT, jump.RIGHT), (jump.RIGHT, jump.LEFT)):
            history = [left]*9 + [right]*2
            for age in range(6, 10):
                self.assertFalse(jump._clear(history + [0]*age, spear_cart=True))
            self.assertTrue(jump._clear(history + [0]*10, spear_cart=True))
            self.assertTrue(jump._clear(history + [0]*6))
        for seat in range(1, 5):
            self.setUp()
            self.seat(seat, 13)
            self.s["players"][seat]["gauge_full"] = 4
            self.warm(seats=(seat,), keys=[jump.LEFT]*9 + [jump.RIGHT]*2)
            guard = {seat: jump.RIGHT | jump.C}
            for _ in range(7):
                self.assertEqual(self.step(managed=(seat,), eligible=(seat,), guarding=guard), {seat: 0})
            self.assertEqual(self.step(managed=(seat,), eligible=(seat,), guarding=guard), {})
            self.assertEqual(self.ev.stats["started"], 0)
            self.assertNotIn(seat, self.ev.active)

    def test_cart_jump_release_stays_short_without_meter_or_after_a_long_turn(self):
        for bars, right in ((0, 2), (5, 7)):
            self.setUp()
            self.s["players"][1]["gauge_full"] = bars
            self.warm(keys=[jump.LEFT]*9 + [jump.RIGHT]*right)
            for _ in range(6):
                self.assertEqual(self.step(), {1: 0})
            self.assertEqual(self.step(), {1: jump.B})

    def test_continued_danger_without_hud_then_landing(self):
        self.warm()
        self.assertEqual(self.step(), {1: jump.B})
        self.assertEqual(self.step(-8), {1: 0})
        p = self.s["players"].pop(1)
        self.s["pause_combat"] = True
        for n in range(2, 81):
            z = -60 if n <= 24 else -90 if n <= 48 else -128
            self.assertEqual(self.step(z), {1: jump.B if n in (24, 48) else 0})
        self.s["players"][1] = p
        self.s["pause_combat"] = False
        self.assertEqual(self.step(0), {})
        self.assertFalse(self.ev.active)
        for field in ("started", "takeoff", "second", "third", "landed"):
            self.assertEqual(self.ev.stats[field], 1)

    def test_breakout_on_touchdown_only_changes_the_outcome_counter(self):
        self.warm()
        self.assertEqual(self.step(), {1: jump.B})
        for age in range(1, 105):
            z = -82 if age <= 24 else -163 if age <= 48 else -169 if age <= 103 else -9
            self.assertEqual(self.step(z), {1: jump.B if age in (24, 48) else 0})
        self.assertEqual(self.ev.stats["third"], 1)
        self.guard.bursting.add(1)
        cooldown = self.f + 60
        self.assertEqual(self.step(0, execute=(jump.B | A,)), {})
        self.assertEqual(self.ev.stats["landed"], 1)
        self.assertEqual(self.ev.stats["cancelled"], 0)
        self.assertEqual(self.ev._until[1], cooldown)
        self.assertFalse(self.ev.active)
        self.guard.bursting.clear()
        self.assertEqual(self.step(), {})
        self.assertEqual(self.ev.stats["landed"], 1)

    def test_landing_intercept_on_the_fourth_seat_does_not_take_the_first_pad(self):
        self.seat(4, 6)
        both = (1, 4)
        self.warm(both)
        self.assertEqual(self.step(managed=both, eligible=both), {1: jump.B, 4: jump.B})
        self.motion[39]["vertical_offset"] = -9
        self.step(-9, managed=both, eligible=both)
        self.guard.air.reasons[4] = "落点"
        self.motion[39]["vertical_offset"] = 0
        actual = self.step(-4, managed=both, eligible=both, execute=(0, 0, 0, jump.C))
        self.assertEqual(actual, {1: 0})
        self.assertEqual(self.ev.active, {1})
        self.assertEqual(self.ev.stats["landed"], 1)
        self.assertEqual(self.ev.stats["cancelled"], 0)

    def test_do_not_turn_a_guard_interruption_or_a_stale_position_into_a_landing(self):
        for failure in ("airborne", "queued", "no_hud", "knocked_down", "swapped", "changed_life",
                        "damage", "unmanaged", "menu", "no_height", "pause", "no_role"):
            with self.subTest(failure=failure):
                self.setUp()
                self.s["players"][1]["lives_with_current"] = 2
                self.warm()
                self.step()
                self.step(0 if failure == "queued" else -8)
                self.guard.bursting.add(1)
                if failure == "no_hud":
                    self.s["players"].clear()
                if failure == "knocked_down":
                    self.motion[36]["mode"] = 8
                if failure == "swapped":
                    self.seat(1, 6)
                if failure == "changed_life":
                    self.s["players"][1]["lives_with_current"] = 1
                if failure == "damage":
                    self.combat[36]["hp"] -= 2
                if failure == "menu":
                    self.s["players"][1]["open_panel"] = "items"
                if failure == "pause":
                    self.s["pause_combat"] = True
                if failure == "no_role":
                    self.combat[36].pop("form")
                z = -2 if failure == "airborne" else None if failure == "no_height" else 0
                self.assertEqual(self.step(z, managed=() if failure == "unmanaged" else (1,)), {})
                self.assertEqual(self.ev.stats["landed"], 0)
                self.assertFalse(self.ev.active)
                if failure == "damage":
                    self.assertEqual(self.ev.stats["hit"], 1)

    def test_passing_threat_needs_only_one_jump(self):
        self.warm()
        self.step()
        self.s["sprites"] = []
        for _ in range(40):
            self.assertEqual(self.step(-40), {1: 0})
        self.assertEqual(self.step(), {})
        self.assertEqual(self.ev.stats["second"], 0)
        self.assertEqual(self.ev.stats["landed"], 1)

    def test_missing_takeoff_or_missing_vertical_impulse(self):
        for height in (0, -52):
            with self.subTest(height=height):
                self.ev = jump.Evasion()
                self.warm()
                self.step()
                actions = [self.step(height).get(1) for _ in range(50)]
                self.assertEqual(actions.count(jump.B), int(height < 0))
                self.assertEqual(self.ev.stats["missed"], 1)
                self.assertEqual(self.ev.stats["second"], 0)
                self.assertEqual(self.ev.stats["landed"], 0)

    def test_urgent_defense_or_final_pad_override(self):
        self.warm()
        self.guard.bursting.add(1)
        self.assertEqual(self.step(), {})
        self.guard.bursting.clear()
        self.guard.air.reasons[1] = "落点"
        self.assertEqual(self.step(), {})
        self.guard.air.reasons.clear()
        self.assertEqual(self.step(execute=(0,)), {1: jump.B})
        self.assertFalse(self.ev.active)
        self.assertEqual(self.ev.stats["started"], 0)

    def test_damage_stops_early(self):
        self.warm()
        self.step()
        self.combat[36]["hp"] -= 4
        self.assertEqual(self.step(-6), {})
        self.assertFalse(self.ev.active)
        self.assertEqual(self.ev.stats["hit"], 1)

    def test_discontinuity_does_not_carry_airborne_state(self):
        self.warm()
        self.step()
        self.step(-8)
        self.f += 3
        self.assertEqual(self.step(-32), {})
        self.assertFalse(self.ev.active)
        self.s["prompt"] = True
        self.assertEqual(self.step(), {})

    def flank(self):
        self.s["sprites"] = []
        self.s["enemies"] = [dict(slot=1), dict(slot=2)]
        self.guard.reasons.clear()
        for slot, x in ((28, 144), (29, 296)):
            self.combat[slot] = dict(hp=39, role=59)
            self.motion[slot] = dict(world_x=x, world_y=180, mode=2, vertical_offset=0)
        self.motion[28]["mode"] = 3

    def test_boss_role_is_not_a_flanker_before_its_bar_appears(self):
        self.warm()
        self.flank()
        for role in (26, 32, 40, 42, 46):
            self.combat[29]["role"] = role
            self.assertEqual(self.step(), {})
        self.combat[29]["role"] = 59
        self.assertEqual(self.step(), {1: jump.B})

    def test_cart_in_another_lane_neither_enables_nor_delays_a_jump(self):
        self.warm()
        side = (158, 152, 192, 73, 8, 1, 0x780330)
        self.s["sprites"] = [side]
        self.assertEqual(self.step(), {})
        self.s["sprites"] = [(236, 115, 192, 73, 8, 1, 0x780330)]
        self.assertEqual(self.step(), {1: jump.B})

    def test_cart_waits_for_an_executed_guard_to_release(self):
        self.warm(keys=(0, 0, 0, 0, 0, jump.RIGHT | jump.C))
        for _ in range(6):
            self.assertEqual(self.step(), {})
        self.assertEqual(self.step(), {1: jump.B})

    def test_overlapping_carts_never_let_a_farther_cart_hide_an_imminent_hit(self):
        self.warm()
        near = (158, 115, 192, 73, 8, 1, 0x780330)
        crossing = (121, 115, 192, 73, 8, 1, 0x780330)
        for carts in ((CART, near), (near, CART), (CART, crossing)):
            self.s["sprites"] = carts
            self.assertEqual(self.step(), {})
        self.s["sprites"] = [(158, 152, 192, 73, 8, 1, 0x780330), CART]
        self.assertEqual(self.step(), {1: jump.B})

    def test_covered_attack_leaves_the_partner_free_to_hit(self):
        self.seat(4, 5)
        self.warm((1, 4))
        self.flank()
        self.motion[39].update(world_x=165, world_y=183, mode=3)
        self.guard.reasons[4] = "近身迎击"
        guard = {4: jump.LEFT | jump.C}
        self.assertEqual(self.step(managed=(1, 4), guarding=guard), {})
        # The other enemy attacks from the unprotected side.
        self.motion[29]["mode"] = 3
        self.assertEqual(self.step(managed=(1, 4), guarding=guard), {1: jump.B})

    def test_support_needs_a_real_guard_between_player_and_attacker(self):
        self.seat(3, 6)
        self.flank()
        self.motion[28]["mode"] = 2
        self.motion[29]["mode"] = 3
        self.guard.reasons[3] = "近身迎击"
        for x, y, z, key in ((266, 180, 0, 0), (266, 180, 0, jump.LEFT | jump.C),
                             (266, 180, -5, jump.RIGHT | jump.C), (266, 230, 0, jump.RIGHT | jump.C),
                             (314, 180, 0, jump.RIGHT | jump.C), (187, 180, 0, jump.RIGHT | jump.C)):
            with self.subTest(x=x, y=y, z=z, key=key):
                self.ev = jump.Evasion()
                self.warm((1, 3))
                self.motion[38].update(world_x=x, world_y=y, vertical_offset=z)
                self.assertEqual(self.step(managed=(1, 3), guarding={3: key}), {1: jump.B})

    def test_support_does_not_cancel_cart_or_inflight_followup(self):
        self.seat(2, 5)
        self.warm((1, 2))
        self.motion[37]["world_x"] = 168
        guard = {2: jump.LEFT | jump.C}
        self.assertEqual(self.step(managed=(1, 2), guarding=guard), {1: jump.B})
        self.flank()
        for _ in range(23):
            self.assertEqual(self.step(-52, managed=(1, 2), guarding=guard), {1: 0})
        self.assertEqual(self.step(-52, managed=(1, 2), guarding=guard), {1: jump.B})

    def test_life_change_or_down_pose_cancels_even_if_hp_never_reached_zero(self):
        for record in (dict(lives_with_current=0), dict(lives_with_current=1),
                       dict(lives_with_current=3), dict(pose_hint="down")):
            with self.subTest(record=record):
                self.ev = jump.Evasion()
                self.seat(1, 13)
                p = self.s["players"][1]
                p["lives_with_current"] = 2
                self.warm()
                self.assertEqual(self.step(), {1: jump.B})
                self.step(-8)
                self.s["players"].pop(1)
                for _ in range(22):
                    self.assertEqual(self.step(-52), {1: 0})
                self.s["players"][1] = p
                p.update(record)
                self.assertEqual(self.step(-52), {})
                self.assertFalse(self.ev.active)
                self.assertEqual(self.ev.stats["second"], 0)

    def test_landing_step_checks_free_side_and_releases_it(self):
        self.warm()
        self.flank()
        self.motion[28]["world_y"] = 176
        self.assertEqual(self.step(), {1: jump.B})
        self.step(-32)
        self.assertEqual(self.step(), {1: jump.DOWN})
        self.motion[29]["world_y"] = 190
        self.assertEqual(self.step(), {})
        self.assertFalse(self.ev.active)

    def test_partial_hud_on_descent_is_still_in_air(self):
        self.warm()
        self.step()
        self.step(-30)
        self.s["players"][1]["position_valid"] = False
        self.s["pause_combat"] = True
        self.assertEqual(self.step(-18), {1: 0})
        self.s["players"][1]["character_id"] = 6
        self.assertEqual(self.step(-12), {})
        self.assertFalse(self.ev.active)

    def test_do_not_replace_a_boss_or_projectile_response(self):
        self.warm()
        self.flank()
        self.guard.reasons[1] = "飞箭"
        self.assertEqual(self.step(), {})
        self.guard.reasons.clear()
        self.s["enemies"][1]["is_boss"] = True
        self.assertEqual(self.step(), {})

    def test_flanking_requires_an_attack_with_both_sides_in_lane(self):
        self.warm()
        self.flank()
        self.motion[28]["mode"] = 2
        self.assertEqual(self.step(), {})
        self.motion[28]["mode"] = 3
        self.motion[29]["world_y"] = 140
        self.assertEqual(self.step(), {})
        self.motion[29]["world_y"] = 180
        self.assertEqual(self.step(), {1: jump.B})


if __name__ == "__main__":
    unittest.main()
