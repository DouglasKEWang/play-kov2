"""Safe inventory triage and verified menu clicks, without a game or a window."""
import unittest

if __package__:
    from . import live_pack as pack
    from .pgm import B, C, D
    from .test_live_duo import stack
else:
    import live_pack as pack
    from pgm import B, C, D
    from test_live_duo import stack


class Priorities(unittest.TestCase):
    def test_starters_only_when_upgraded_and_all_moves_available(self):
        for hero in (6, 15):
            self.assertTrue(pack.replaceable(hero, "0x024E", "0x024F"))
            self.assertFalse(pack.replaceable(hero, "0x024E", "0x0250"))
            self.assertFalse(pack.replaceable(hero, "0x024F", "0x0250"))
        self.assertTrue(pack.replaceable(7, "0x0251", "0x0253"))
        for hero in (None, True, -1, 99, 8, 17, 3):
            self.assertFalse(pack.replaceable(hero, "0x0251", "0x0253"))
        for hero in (8, 17):
            starter, *options = pack.weapons.CHALLENGE[8]
            for other in options:
                self.assertFalse(pack.replaceable(hero, f"0x02{starter:02X}", f"0x02{other:02X}"))
        for new in (None, "0x024E", "0xFFFF", "0x0253"):
            self.assertFalse(pack.replaceable(6, "0x024E", new))

    def test_tiger_tally_and_seals_are_named_and_keep_zero_uses_visible(self):
        slots = [dict(slot=i, id=code, count=1) for i, code in enumerate(("0x0235", "0x0238"), 1)]
        seat = dict(item_candidates=slots, spent_seals=[dict(slot=3, id="0x0239", count=0)])
        self.assertEqual([(r["item"], r["priority"]) for r in pack.rank({1: seat})],
                         [("甘宁令", 2), ("曹操令", 2), ("虎符", 4)])

    def test_small_party_advice_agrees_with_the_weapon_in_hand(self):
        p = dict(character_id=5, weapon_id_hint="0x0262",
                 item_candidates=[dict(slot=2, id="0x024C", count=1)])
        for team in ({1: p}, {1: p, 2: {}}):
            self.assertEqual(pack.rank(team)[0]["priority"], 5)
            self.assertEqual(pack.rank(team, required=("0x024C",))[0]["priority"], 1)
        self.assertEqual(pack.rank({1: p, 2: {}, 3: {}})[0]["priority"], 2)
        p["weapon_id_hint"] = None
        self.assertEqual(pack.rank({1: p})[0]["priority"], 2)
        p["weapon_id_hint"] = "0x024C"
        p["item_candidates"][0]["id"] = "0x0262"
        self.assertEqual(pack.rank({1: p})[0]["priority"], 2)

    def test_team_order_is_advice_and_never_splits_a_stack(self):
        one = dict(character_id=6, weapon_id_hint="0x024F", item_candidates=[
            dict(slot=1, id="0x024E", count=1), dict(slot=2, id="0x022B", count=4),
            dict(slot=3, id="0x0231", count=1), dict(slot=4, id="0xFFFF", count=2)],
            spent_seals=[dict(slot=5, id="0x0234", count=0)])
        two = dict(item_candidates=[dict(slot=1, id="0x021B", count=1),
                                    dict(slot=2, id="0x021E", count=1),
                                    dict(slot=3, id="0x0220", count=1)])
        team = {1: one, 2: two}
        original = repr(team)
        rows = pack.rank(team)
        self.assertEqual([r["priority"] for r in rows], [1, 1, 2, 2, 3, 3, 4, 5])
        self.assertEqual(rows[-1]["id"], "0x024E")
        rows = pack.rank(team, fire=True, turtle=True, required=("0x0231",))
        self.assertEqual([r["priority"] for r in rows], [1, 1, 1, 1, 1, 2, 4, 5])
        self.assertEqual(next(r for r in rows if r["id"] == "0x022B")["count"], 4)
        self.assertEqual(repr(team), original)


class Menu(unittest.TestCase):
    def setUp(self):
        self.p = dict(character_id=6, weapon_id_hint="0x024E")
        self.s = dict(chapter=2, players={1: self.p}, pause_combat=False)
        stack(self.p, "0x024F")
        self.change = pack.Upgrade(100, 1, self.p)

    def poll(self, age):
        return self.change.poll(age + 100, self.s)

    def choose(self):
        self.assertEqual(self.poll(25), C)
        self.p.update(open_panel="items", panel_closed=False,
                      panel_slots=[dict(id="0x024F", selected=False, direction=6)])
        self.assertEqual(self.poll(46), pack.items.VECTOR["6"])
        self.p["panel_slots"][0]["selected"] = True
        self.assertEqual(self.poll(62), C)
        self.p.update(open_panel=None, panel_closed=True, panel_slots=[])

    def swap(self):
        self.choose()
        self.assertEqual(self.poll(80), D)
        self.p["weapon_id_hint"] = "0x024F"
        stack(self.p, "0x024E")

    def test_confirmed_swap_and_discard(self):
        self.swap()
        self.assertEqual(self.poll(115), B | C)
        self.p.update(item_candidates=[], inventory_slot_count=0)
        self.assertEqual(self.poll(141), 0)
        self.assertEqual(self.change.done, 241)
        self.assertIsNone(self.change.failure)

    def test_old_hud_without_new_hand_does_not_authorize_discard(self):
        self.swap()
        self.p["weapon_id_hint"] = "0x024E"
        self.assertEqual(self.poll(115), 0)
        self.assertTrue(self.change.failure)

    def test_unexpected_extra_item_does_not_authorize_discard(self):
        self.swap()
        self.p["item_candidates"].append(dict(slot=2, id="0x021B", count=1))
        self.p["inventory_slot_count"] += 1
        self.assertEqual(self.poll(115), 0)
        self.assertTrue(self.change.failure)

    def test_failure_never_retries(self):
        self.choose()
        self.p["hud_item_id"] = "0x022B"
        self.assertEqual(self.poll(80), 0)
        self.assertTrue(self.change.failure)
        self.p["hud_item_id"] = "0x024F"
        self.assertEqual(self.poll(80), 0)
        self.assertEqual(self.poll(115), 0)

    def test_no_panel_no_discard(self):
        self.assertEqual(self.poll(25), C)
        self.assertEqual(self.poll(46), 0)
        self.assertTrue(self.change.failure)

    def test_no_receipt_on_failed_drop(self):
        self.swap()
        self.assertEqual(self.poll(115), B | C)
        self.assertEqual(self.poll(141), 0)
        self.assertTrue(self.change.failure)
        self.assertIsNone(self.change.done)
