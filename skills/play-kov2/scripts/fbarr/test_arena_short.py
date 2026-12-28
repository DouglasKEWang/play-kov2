"""短招只依据当前局面确定方向，限定长度和可用按键。"""

import unittest
from unittest.mock import patch

if __package__:
    from . import arena_short, pgm
else:
    import arena_short
    import pgm


class ShortActionTest(unittest.TestCase):
    def setUp(self):
        self.player = dict(weapon_id_hint="0x0242", gauge_full=5)
        self.combat = {36: dict(role=2, form=2, hp=90), 28: dict(role=30, form=30, hp=600)}
        self.me = dict(world_x=200, world_y=190, vertical_offset=0, mode=2)
        self.target = dict(self.me, world_x=250)
        self.motion = {36: self.me, 28: self.target}

    def scene(self):
        return arena_short.scan(self.combat, self.motion, (28, 29))

    def keys(self, command):
        return arena_short.masks(command, *self.scene())

    def test_snapshot_includes_weapon_gauge_both_bodies_and_attack_group(self):
        self.target.update(mode=3, attack_group=4)
        key = arena_short.feature(*self.scene(), self.player)
        self.assertEqual(key, ("0x0242", 5, 2, 90, 200, 190, 2, 0, 0, 28, 30, 600, 250, 190, 3, 0, 4))
        self.player["gauge_full"] = 2
        self.assertNotEqual(key, arena_short.feature(*self.scene(), self.player))
        self.combat[29] = dict(role=36, form=36, hp=300)
        self.motion[29] = dict(self.me, world_x=402)
        self.assertEqual(len(arena_short.feature(*self.scene(), self.player)), 25)

    def test_rank_by_lane_and_range_and_deprioritize_fallen(self):
        self.combat[29] = dict(role=36, form=36, hp=300)
        self.motion[29] = dict(self.me, world_x=211, world_y=205)
        self.assertEqual(self.scene()[1][0][0], 28)
        self.motion[29]["world_y"] = 191
        self.assertEqual(self.scene()[1][0][0], 29)
        self.motion[29]["mode"] = 8
        self.assertEqual(self.scene()[1][0][0], 28)
        self.combat[28]["hp"] = 0
        self.assertEqual([slot for slot, _ in self.scene()[1]], [29])

    def test_missing_position_or_non_integer_not_a_valid_body(self):
        for part in ("world_x", "world_y", "mode", "vertical_offset"):
            for which in (self.me, self.target):
                with self.subTest(field=part, controlled=which is self.me):
                    value = which.pop(part)
                    self.assertIsNone(self.scene())
                    which[part] = True
                    self.assertIsNone(self.scene())
                    which[part] = value

    def test_missing_identity_zero_negative_or_ambiguous_health_ignored(self):
        for row in (
            dict(hp=100),
            dict(role=30, hp=100),
            dict(role=True, form=True, hp=100),
            dict(role=30, form=31, hp=100),
            dict(role=30, form=30, hp=0),
            dict(role=30, form=30, hp=-1),
            dict(role=30, form=30, hp=True),
        ):
            with self.subTest(row=row):
                self.combat[28] = row
                self.assertIsNone(self.scene())

    def test_all_short_moves_have_a_finite_safe_mask(self):
        moves = (
            "连打 点按 起手 回身 拉齐 冲撞 蹲避 突围 跳攻 稳住 上 下 进 退 上进 上退 下进 下退 "
            "挡 背挡 长挡 快刺 快挑 28A 236A 6A 46B 28B 82B 236B 41236B"
        ).split()
        for command in moves:
            with self.subTest(command=command):
                keys = self.keys(command)
                self.assertTrue(1 <= len(keys) <= 30)
                for key in keys:
                    self.assertEqual(pgm.keymask(key), key)
                    self.assertFalse(key & (pgm.COIN | pgm.START | pgm.D))
        with self.assertRaises(ValueError):
            self.keys("D")

    def test_directional_moves_mirror_horizontal_component_only(self):
        for command in (
            "进",
            "退",
            "上进",
            "下退",
            "起手",
            "回身",
            "挡",
            "背挡",
            "冲撞",
            "跳攻",
            "236A",
            "236B",
            "46B",
            "41236B",
            "28A",
        ):
            with self.subTest(command=command):
                self.target["world_x"] = 255
                right = self.keys(command)
                self.target["world_x"] = 145
                left = self.keys(command)
                mirror = tuple(
                    k ^ (pgm.LEFT | pgm.RIGHT) if k & (pgm.LEFT | pgm.RIGHT) else k for k in right
                )
                self.assertEqual(left, mirror)

    def test_facing_guard_and_dash(self):
        self.assertEqual(self.keys("挡"), (pgm.RIGHT | pgm.C,) * 16 + (0,))
        self.assertEqual(self.keys("背挡")[0], pgm.LEFT | pgm.C)
        self.assertEqual(self.keys("长挡"), (pgm.RIGHT | pgm.C,) * 29 + (0,))
        self.assertEqual(
            self.keys("冲撞")[:10], (pgm.RIGHT,) * 3 + (0, 0) + (pgm.RIGHT,) * 3 + (pgm.A,) * 2
        )
        self.assertEqual(self.keys("突围")[:3], (pgm.A | pgm.B, pgm.A | pgm.B, 0))

    def test_alignment_is_bounded_and_never_moves_when_lined_up(self):
        self.assertEqual(self.keys("拉齐")[:3], (0, 0, pgm.A))
        self.target["world_y"] = 129
        self.assertEqual(self.keys("拉齐")[:12], (pgm.UP,) * 11 + (0,))
        self.target["world_y"] = 222
        self.assertEqual(self.keys("拉齐")[:12], (pgm.DOWN,) * 11 + (0,))

    def test_known_weapon_seals_take_precedence_over_role_defaults(self):
        self.assertEqual(arena_short.casts(6, "0x0250"), ("236B",))
        self.assertEqual(arena_short.casts(17, "0x0250"), ("236B",))
        self.assertNotIn("236B", arena_short.casts(14, "0x0246"))
        self.assertIn("236B", arena_short.casts(3, "0x0246"))
        self.assertEqual(arena_short.casts(20, "0x0255"), ())
        self.assertEqual(arena_short.casts(9, "0x0255"), ("28B",))

    def test_unknown_weapon_wrong_owner_and_non_weapon_deny_cast(self):
        for role, code in (
            (6, None),
            (6, "invalid"),
            (6, "0x022D"),
            (6, "0x0242"),
            (6, "0x02FF"),
            (31, "0x024F"),
            (5, "0x0262"),
        ):
            with self.subTest(role=role, code=code):
                self.assertEqual(arena_short.casts(role, code), ())
        with patch.object(arena_short, "blocked", return_value=None):
            self.assertEqual(arena_short.casts(6, "0x024F"), ())

    def test_exhausted_or_reserved_gauge_does_not_offer_specials(self):
        choices = arena_short.options(*self.scene(), self.player)
        specials = set(arena_short.CASTS[2])
        self.assertEqual(set(choices) & specials, specials)
        self.assertEqual(len(set(choices)), len(choices))
        self.assertFalse(
            specials.intersection(arena_short.options(*self.scene(), self.player, can_cast=False))
        )
        self.player["gauge_full"] = 0
        self.assertFalse(specials.intersection(arena_short.options(*self.scene(), self.player)))

    def test_do_not_pay_health_to_escape_when_low(self):
        self.target["mode"] = 3
        self.assertIn("突围", arena_short.options(*self.scene(), self.player))
        self.combat[36]["hp"] = 8
        self.assertNotIn("突围", arena_short.options(*self.scene(), self.player))

    def test_all_roles_offer_executable_moves_at_multiple_ranges(self):
        for role in arena_short.PLAYER_ROLES:
            self.combat[36].update(role=role, form=role)
            for dx, dy, mode in ((45, 0, 2), (27, -6, 3), (-32, 38, 2), (190, 0, 2)):
                with self.subTest(role=role, dx=dx, dy=dy, mode=mode):
                    self.target.update(world_x=200 + dx, world_y=190 + dy, mode=mode)
                    choices = arena_short.options(*self.scene(), dict(gauge_full=0))
                    self.assertTrue(choices)
                    self.assertTrue(all(1 <= len(self.keys(name)) <= 30 for name in choices))
