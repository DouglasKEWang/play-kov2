"""Stance, weapon and contact checks for voluntary C-mode specials."""

import unittest

if __package__:
    from .arena_policy import validate
    from .arena_panel import Panel
    from .arena_short import air_response, feature, legal_special, masks, options, scan
    from .pgm import A, B, DOWN
else:
    from arena_policy import validate
    from arena_panel import Panel
    from arena_short import air_response, feature, legal_special, masks, options, scan
    from pgm import A, B, DOWN


def foe(role=44, hp=314):
    return role, hp, 337, 181, 2, -66, 0


def player(role=6, z=-50):
    return role, 84, 311, 181, 6 if z else 2, z, 0


def sight(p, hp=314, role=44, slot=28, z=-50, self_hp=84):
    me = list(player(17 if p.get("character_id") == 15 else 6, z))
    me[1] = self_hp
    if me[0] == 17:
        me[4] = 2
    actor, feet = {}, {}
    for k, v in ((36, me), (slot, foe(role, hp))):
        actor[k] = dict(role=v[0], form=v[0], hp=v[1])
        feet[k] = dict(zip(("world_x", "world_y", "mode", "vertical_offset", "attack_group"), v[2:]))
    return dict(players={1: p}), actor, feet, (slot,)


class Stance(unittest.TestCase):
    def test_air_spear_needs_an_airborne_swordsman(self):
        for role, portrait in ((4, 4), (15, 13)):
            hand = dict(gauge_full=2, weapon_id_hint="0x0249")
            t = ((28, foe()),)
            floor = options(player(role, 0), t, hand)
            self.assertIn("82B", floor)
            self.assertNotIn("236B", floor)
            self.assertIn("236B", options(player(role), t, hand))
            for mode, z, charge, sword in [
                (2, 0, 2, "0x0249"),
                (8, -4, 2, "0x0249"),
                (6, -4, 2, "0x024A"),
                (6, -4, 0, "0x0249"),
            ]:
                self.assertFalse(legal_special(portrait, sword, charge, mode, z, "236B"))

    def test_caster_has_anti_air(self):
        self.assertIn(
            "28B", options(player(8, 0), ((28, foe()),), dict(gauge_full=1, weapon_id_hint="0x0251"))
        )

    def test_weapon_or_meter_can_veto_a_table_entry(self):
        row = ["0x0249", 2, *player(4), 28, *foe(), "236B"]
        self.assertEqual(len(validate([row], 4, False)), 1)
        for column, bad in ((0, "0x024A"), (0, None), (1, 0), (1, None), (7, 0)):
            alt = row[:]
            alt[column] = bad
            with self.assertRaises(ValueError):
                validate([alt], 4, False)

    def test_airborne_followups_not_for_ground_or_other_portraits(self):
        for hero, z in ((6, 0), (17, 0), (5, -17), (15, -17)):
            for action in ("空中下刺", "追加一击"):
                with self.assertRaises(ValueError):
                    validate([[None, 0, *player(hero, z), 28, *foe(), action]], hero, False)


class ConfirmedContact(unittest.TestCase):
    def detail(self, dt=9, portrait=6, **next_args):
        p = dict(gauge_full=0, character_id=portrait, weapon_id_hint="0x024F")
        start = sight(p)
        end = sight(p, **next_args)

        def key(item):
            return feature(*scan(*item[1:]), p)

        action = "空中下刺"
        choices = {key(start): action}
        if key(end) != key(start):
            choices[key(end)] = "追加一击"
        device = Panel(portrait, choices)
        device.backup.decide = lambda *a, **kw: (0,)
        device.backup.labels = {1: "重新观察"}
        self.assertEqual(device.decide(51, *start)[0], DOWN)
        for j in range(1, 9):
            device.decide(51 + j, *start)
        return device.decide(51 + dt, *end)

    def test_discrete_press_only_after_health_falls(self):
        self.assertEqual(self.detail(hp=310), (A, "应对 追加一击"))
        for args in (
            dict(hp=315),
            dict(hp=310, slot=29),
            dict(hp=310, role=37),
            dict(hp=310, self_hp=70),
            dict(hp=310, z=0),
            dict(hp=310, dt=10),
        ):
            with self.subTest(args=args):
                self.assertEqual(self.detail(**args)[0], 0)

    def test_hit_pause_cannot_repeat_the_same_hit(self):
        def step(frame, hp, previous):
            return air_response("追加一击", frame, player(), ((29, foe(37, hp)),), previous)

        _, first = air_response("空中下刺", 50, player(), ((29, foe(37, 395)),), None)
        seq, second = step(59, 385, first)
        self.assertEqual(seq[0], A)
        self.assertEqual(step(67, 385, second), ((0,) * 8, None))
        seq, third = step(67, 379, second)
        self.assertEqual(seq[0], A)
        self.assertEqual(step(75, 379, third), ((0,) * 8, None))
        self.assertEqual(step(75, 373, third), ((0,) * 8, None))
        self.assertEqual(step(68, 379, second), ((0,) * 8, None))

    def test_needle_pulses_stop_and_do_not_press_jump(self):
        for label in ("空中下刺", "追加一击"):
            seq = masks(label, player(), ((28, foe()),))
            self.assertLessEqual(len(seq), 9)
            self.assertTrue(any(k & A for k in seq))
            self.assertFalse(any(k & ~(A | DOWN) for k in seq))
            self.assertFalse(seq[-1])

    def test_second_dancer_rechecks_stance_in_the_strike_frame(self):
        for change in ("none", "down", "hurt", "gone", "panel", "missing", "aim"):
            p = dict(gauge_full=0, character_id=15, weapon_id_hint="0x024F")
            start = sight(p)
            k = feature(*scan(*start[1:]), p)
            self.assertEqual(len(validate([[*k, "空中下刺"]], 15, False)), 1)
            device = Panel(15, {k: "空中下刺"})
            self.assertEqual(device.decide(80, *start)[0], DOWN)
            new = dict(z=0) if change == "down" else dict(self_hp=71) if change == "hurt" else {}
            if change == "aim":
                new.update(slot=29)
            if change == "gone":
                new.update(hp=0)
            if change == "panel":
                p["open_panel"] = "items"
            if change == "missing":
                p["character_id"] = None
            pad, _ = device.decide(81, *sight(p, **new))
            self.assertEqual(pad, DOWN | A if change == "none" else 0, change)
            if change != "none":
                self.assertIsNone(device.needle)
                self.assertFalse(device.active)

    def test_second_dancer_requires_a_fresh_foe_health_change(self):
        self.assertEqual(self.detail(hp=308, portrait=15), (A, "应对 追加一击"))
        for args in (
            dict(hp=314),
            dict(hp=308, slot=29),
            dict(hp=308, role=37),
            dict(hp=308, self_hp=77),
            dict(hp=308, z=0),
            dict(hp=308, dt=10),
        ):
            with self.subTest(args=args):
                self.assertEqual(self.detail(portrait=15, **args)[0], 0)

        def point(frame, hp, prev):
            return air_response("追加一击", frame, player(17), ((29, foe(37, hp)),), prev)

        _, first = air_response("空中下刺", 50, (17, 84, 311, 181, 2, -56, 0), ((29, foe(37, 395)),), None)
        seq, second = point(59, 385, first)
        self.assertEqual(seq[0], A)
        self.assertEqual(point(67, 385, second), ((0,) * 8, None))
        self.assertEqual(point(67, 379, second), ((0,) * 8, None))

    def test_second_dancer_jump_has_no_direction_or_attack(self):
        for fault in ("ok", "hurt", "open", "airborne", "changed_target", "interrupted", "uncertain"):
            p = dict(gauge_full=3, character_id=15, weapon_id_hint="0x024F", panel_closed=True)
            floor = sight(p, z=0)
            k = feature(*scan(*floor[1:]), p)
            table = validate([[*k, "原地跳"]], 15, False)
            device = Panel(15, table)
            for f in (0, 1):
                self.assertEqual(device.decide(f, *floor)[0], 0)
            if fault == "interrupted":
                device.interrupt(2)
                self.assertFalse(device.active)
                self.assertIsNone(device.pending_b)
                continue
            if fault == "open":
                p["open_panel"] = "items"
            if fault == "uncertain":
                p.pop("panel_closed")
            if fault == "changed_target":
                floor = sight(p, z=0, slot=29)
            if fault == "hurt":
                floor = sight(p, z=0, self_hp=80)
            if fault == "airborne":
                floor = sight(p, z=-25)
            key, _ = device.decide(2, *floor)
            if fault == "ok":
                self.assertEqual([key, *device.active], [B, B] + [0] * 18)
            else:
                self.assertFalse(key)
                self.assertFalse(device.active)

    def test_second_dancer_does_not_interrupt_other_airborne_animations(self):
        p = dict(gauge_full=0, character_id=15, weapon_id_hint="0x024F")
        for mode, z in ((6, -67), (3, -75), (2, 0), (2, -17)):
            sample = sight(p, z=z)
            sample[2][36]["mode"] = mode
            k = feature(*scan(*sample[1:]), p)
            with self.assertRaises(ValueError):
                validate([[*k, "空中下刺"]], 15, False)
            if z:
                with self.assertRaises(ValueError):
                    validate([[*k, "原地跳"]], 15, False)
