"""Per-hero weapon preferences and the single-spare limit."""
import unittest

if __package__:
    from . import live_weapon_policy as policy, weapon_data
else:
    import live_weapon_policy as policy
    import weapon_data


class WeaponPolicy(unittest.TestCase):
    def test_weapon_recognition_includes_blocked_variants_only_with_valid_item_code(self):
        for code in weapon_data.IDS.values():
            self.assertTrue(policy.is_weapon(code))
        for value in ("0x0225", "0x026B", "0x025", 0x0255, None, []):
            self.assertFalse(policy.is_weapon(value))

    def test_every_hero_keeps_at_least_one_full_move_weapon(self):
        for hero in range(18):
            starter = f"0x02{weapon_data.CHALLENGE[hero % 9][0]:02X}"
            self.assertTrue(policy.safe(hero, starter))
            self.assertEqual(policy.rank(hero, starter), 1)
            for code in weapon_data.IDS.values():
                with self.subTest(hero=hero, code=code):
                    checked = weapon_data.blocked(hero, int(code, 16) & 255) == ()
                    self.assertEqual(policy.safe(hero, code), checked)
                    self.assertEqual(policy.rank(hero, code) > 0, checked)
                    self.assertFalse(policy.discardable(hero, code, code))
                    if not checked:
                        self.assertFalse(policy.prefer(hero, starter, code))
                        self.assertFalse(policy.discardable(hero, code, starter))
                        self.assertFalse(policy.pickup(hero, starter, {}, code))

    def test_variants_and_untested_weapons_are_distinct(self):
        for bow in ("0x0245", "0x0246", "0x0247"):
            self.assertTrue(policy.prefer(3, "0x0244", bow))
            self.assertFalse(policy.prefer(12, "0x0244", bow))
            self.assertEqual(policy.best(12, bow, {"0x0244": 1}), "0x0244")
        self.assertTrue(policy.prefer(12, "0x0244", "0x025D"))
        self.assertTrue(policy.safe(5, "0x0261"))
        self.assertFalse(policy.safe(14, "0x0261"))
        self.assertFalse(policy.discardable(14, "0x0262", "0x0261"))
        for hero, blocked in ((4, "0x024A"), (13, "0x024A"), (15, "0x0250"),
                              (11, "0x023F"), (11, "0x025C"), (8, "0x0255"), (17, "0x0255")):
            self.assertFalse(policy.safe(hero, blocked))
            self.assertIsNone(policy.best(hero, blocked, {}))

    def test_fire_fan_to_red_sword_or_ice_fallback(self):
        for hero in (5, 14):
            self.assertTrue(policy.prefer(hero, "0x0248", "0x024C"))
            self.assertTrue(policy.prefer(hero, "0x024C", "0x0262"))
            self.assertTrue(policy.prefer(hero, "0x024C", "0x024D"))
            self.assertFalse(policy.pickup(hero, "0x0262", {}, "0x024D"))
            self.assertFalse(policy.discardable(hero, "0x024D", "0x0262"))
            self.assertTrue(policy.discardable(hero, "0x0262", "0x024C"))
            self.assertEqual(policy.best(hero, "0x024C", {"0x024D": 1, "0x0262": 1}), "0x0262")

    def test_never_discard_a_required_weapon_or_the_only_skill_weapon(self):
        for hero in (8, 17):
            self.assertFalse(policy.discardable(hero, "0x0255", "0x0254"))
            self.assertTrue(policy.prefer(hero, "0x0255", "0x0254"))
            self.assertFalse(policy.discardable(hero, "0x0254", "0x0255", protected=("0x0255",)))
        self.assertFalse(policy.discardable(11, "0x0243", "0x021B"))
        self.assertFalse(policy.discardable(4, "0x0249", "0x024C"))

    def test_only_one_free_spare_and_no_uncertain_inventory(self):
        for stock in (None, {"0x024D": 1}, {"0x0262": 1}, {"0x0248": 1}, {"0x024A": 1},
                      {str(i): 1 for i in range(8)}, {"0x021B": -1}):
            self.assertFalse(policy.pickup(5, "0x024C", stock, "0x0262"))
        self.assertTrue(policy.pickup(5, "0x024C", {"0x021B": 2, "0x023A": 0}, "0x0262"))
        for stock in (None, {"0x024C": 1}, {"0x0262": 2}, {"0x024D": True}):
            self.assertIsNone(policy.best(5, "0x024C", stock))
        for hero in (-1, 18, None, True, "5"):
            self.assertFalse(policy.prefer(hero, "0x0248", "0x0262"))
        self.assertFalse(policy.prefer(5, None, "0x0262"))
        self.assertFalse(policy.discardable(5, None, "0x0248"))


if __name__ == "__main__":
    unittest.main()
