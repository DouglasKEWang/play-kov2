"""神龙古水要先核对整包与选中格，再根据数量和气槽确认使用结果。"""

import unittest

if __package__:
    from . import arena_pot, pgm
else:
    import arena_pot
    import pgm


class WaterTest(unittest.TestCase):
    def setUp(self):
        self.water = dict(id=arena_pot.WATER, slot=1, count=1)
        self.player = dict(
            character_id=2,
            gauge_full=0,
            panel_closed=True,
            position_valid=True,
            selected_slot=1,
            hud_item_id=arena_pot.WATER,
            hud_item_count=1,
            item_candidates=[self.water],
            inventory_slot_count=1,
            spent_seals=[],
        )
        self.state = dict(chapter_signal=8, pause_combat=False, players={1: self.player})
        self.combat = {36: dict(role=2, form=2, hp=100), 28: dict(role=30, form=30, hp=700)}
        self.hero = dict(world_x=100, world_y=190, mode=2, vertical_offset=0)
        self.target = dict(self.hero, world_x=400)
        self.motion = {36: self.hero, 28: self.target}
        self.slots = (28,)

    def begin(self):
        self.drink = arena_pot.Drink(0, self.player)

    def poll(self, frame):
        result = self.drink.poll(frame, self.state, self.combat, self.motion, self.slots)
        if result is not None:
            key, reason = result
            self.assertTrue(reason)
            return key

    def calm(self):
        return arena_pot.calm(self.combat, self.motion, self.slots)

    def empty(self):
        self.player.update(
            gauge_full=5,
            item_candidates=[],
            inventory_slot_count=0,
            hud_item_id=None,
            hud_item_count=None,
            selected_slot=None,
        )

    def test_only_one_press_until_confirmed(self):
        self.begin()
        self.assertEqual(self.poll(0), pgm.D)
        for f in range(1, 5):
            self.assertEqual(self.poll(f), 0)
            self.assertFalse(self.drink.success)
        self.empty()
        self.assertIsNone(self.poll(5))
        self.assertTrue(self.drink.success)
        self.assertEqual((self.drink.pressed, self.drink.finished), (0, 5))
        self.assertIsNone(self.poll(6))

    def test_stack_must_drop_by_one_and_gauge_reach_five(self):
        self.water["count"] = self.player["hud_item_count"] = 3
        self.begin()
        self.assertEqual(self.poll(0), pgm.D)
        self.player["gauge_full"] = 5
        self.assertEqual(self.poll(1), 0)
        self.water["count"] = self.player["hud_item_count"] = 1
        self.assertEqual(self.poll(2), 0)
        self.water["count"] = self.player["hud_item_count"] = 2
        self.player["gauge_full"] = 4
        self.assertEqual(self.poll(3), 0)
        self.player["gauge_full"] = 5
        self.assertIsNone(self.poll(4))
        self.assertTrue(self.drink.success)

    def test_not_enough_evidence_when_last_item_vanishes(self):
        self.begin()
        self.assertEqual(self.poll(0), pgm.D)
        self.player["gauge_full"] = 5
        del self.player["item_candidates"]
        self.assertEqual(self.poll(1), 0)
        self.player["item_candidates"] = []
        self.assertEqual(self.poll(2), 0)
        self.player["inventory_slot_count"] = 0
        self.assertEqual(self.poll(3), 0)
        self.assertFalse(self.drink.success)
        self.empty()
        self.assertIsNone(self.poll(4))
        self.assertTrue(self.drink.success)

    def test_complete_inventory_includes_spent_seal(self):
        spent = dict(id="0x023B", slot=2, count=0)
        self.player.update(spent_seals=[spent], inventory_slot_count=2)
        self.begin()
        self.assertEqual(self.poll(0), pgm.D)
        self.empty()
        self.assertEqual(self.poll(1), 0)
        self.player.update(inventory_slot_count=1)
        spent["slot"] = 1
        self.assertIsNone(self.poll(2))
        self.assertTrue(self.drink.success)

    def test_incomplete_duplicate_and_invalid_stack_rejected(self):
        for items, size in (
            ([], 1),
            ([self.water], 2),
            ([dict(self.water, count=0)], 1),
            ([dict(self.water, count=True)], 1),
            ([dict(self.water, count=10)], 1),
            ([self.water, dict(self.water, slot=2)], 2),
            ([self.water, dict(id="0x022D", slot=1, count=1)], 2),
        ):
            with self.subTest(items=items, size=size):
                self.player.update(item_candidates=items, inventory_slot_count=size)
                self.assertEqual(arena_pot.stock(self.player), 0)
                self.begin()
                self.assertIsNone(self.poll(0))

    def test_item_selection_and_confirmation_follow_the_wheel(self):
        self.player.update(selected_slot=None, hud_item_id=None, hud_item_count=None)
        self.begin()
        self.assertEqual(self.poll(0), pgm.C)
        row = dict(self.water, direction=6, selected=False)
        self.player.update(open_panel="items", panel_closed=False, panel_slots=[row])
        self.assertEqual(self.poll(1), 0)
        self.assertEqual(self.poll(13), pgm.RIGHT)
        row["selected"] = True
        self.assertEqual(self.poll(21), pgm.C)
        self.player.update(
            open_panel=None,
            panel_closed=True,
            selected_slot=1,
            hud_item_id=arena_pot.WATER,
            hud_item_count=1,
        )
        self.assertEqual(self.poll(22), 0)
        self.assertEqual(self.poll(29), pgm.D)

    def test_inconsistent_selection_never_uses_item(self):
        for change in (dict(selected_slot=2), dict(hud_item_id="0x022D"), dict(hud_item_count=2)):
            with self.subTest(change=change):
                original = self.player.copy()
                self.player.update(change)
                self.begin()
                self.assertNotEqual(self.poll(0), pgm.D)
                self.assertIsNone(self.drink.pressed)
                self.player.update(original)

    def test_enemy_arrival_closes_menu_without_use(self):
        self.player.update(selected_slot=None, hud_item_id=None)
        self.begin()
        self.assertEqual(self.poll(0), pgm.C)
        self.target["world_x"] = 164
        self.player.update(open_panel="items", panel_closed=False)
        self.assertEqual(self.poll(1), pgm.C)
        self.assertEqual(self.drink.finished, 1)
        self.assertIsNone(self.poll(2))
        self.assertIsNone(self.drink.pressed)
        self.assertFalse(self.drink.success)

    def test_range_check_each_known_enemy(self):
        self.assertTrue(self.calm())
        self.motion[29] = dict(self.hero, world_x=229, world_y=234)
        self.combat[29] = dict(role=36, form=36, hp=800)
        self.assertFalse(self.calm())
        self.slots = (28, 29)
        self.assertFalse(self.calm())
        self.motion[29]["world_y"] = 235
        self.assertTrue(self.calm())
        self.motion[29].update(mode=3, world_x=335, world_y=210)
        self.assertFalse(self.calm())
        self.motion[29]["world_x"] = 340
        self.assertTrue(self.calm())
        self.combat[29]["hp"] = 0
        self.assertFalse(self.calm())

    def test_axe_windup_denies_drink_out_to_edge(self):
        self.combat[28].update(role=39, form=39)
        self.target.update(mode=3, world_x=430, world_y=223)
        self.assertFalse(self.calm())
        self.begin()
        self.assertIsNone(self.poll(0))
        self.assertIsNone(self.drink.pressed)
        self.target["world_x"] = 431
        self.assertTrue(self.calm())
        self.target.update(world_x=400, world_y=224)
        self.assertTrue(self.calm())
        self.target.update(world_x=405, world_y=190, mode=2)
        self.assertTrue(self.calm())

    def test_invalid_fighters_or_missing_positions_do_not_allow_drinking(self):
        self.slots = ()
        self.assertFalse(self.calm())
        self.slots = (28,)
        for obj, key, value in (
            (self.target, "world_y", None),
            (self.hero, "mode", 8),
            (self.hero, "vertical_offset", -3),
            (self.target, "mode", 11),
            (self.combat[28], "form", 31),
        ):
            old, obj[key] = obj[key], value
            self.assertFalse(self.calm())
            obj[key] = old

    def test_pending_drink_abandons_on_change_of_hero_or_stock(self):
        for obj, key, value in (
            (self.player, "gauge_full", 1),
            (self.player, "character_id", 15),
            (self.water, "count", 2),
            (self.state, "chapter_signal", 4),
            (self.combat[36], "hp", 0),
        ):
            self.begin()
            old, obj[key] = obj[key], value
            self.assertIsNone(self.poll(1))
            self.assertIsNone(self.drink.pressed)
            obj[key] = old
        self.begin()
        self.state["players"][2] = dict(self.player)
        self.assertIsNone(self.poll(2))

    def test_no_repeat_when_feedback_never_arrives(self):
        self.begin()
        self.assertEqual(self.poll(0), pgm.D)
        self.assertEqual(self.poll(34), 0)
        self.assertIsNone(self.poll(35))
        self.assertFalse(self.drink.success)
        self.empty()
        self.assertIsNone(self.poll(36))
        self.assertFalse(self.drink.success)

    def test_selection_deadline(self):
        self.begin()
        self.assertIsNone(self.poll(75))
        self.assertEqual(self.drink.finished, 75)
        self.assertFalse(self.drink.success)
