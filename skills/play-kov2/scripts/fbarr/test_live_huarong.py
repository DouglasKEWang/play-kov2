"""Independent opening and safety checks for Huarong seals."""
import unittest

if __package__:
    from . import live_huarong as hr, pgm
    from .test_live_duo import pair
else:
    import live_huarong as hr
    import pgm
    from test_live_duo import pair


class Huarong(unittest.TestCase):
    def setUp(self):
        self.s, self.c, self.m = pair()
        self.s.update(chapter=5, phase_byte=4, prompt=None, boss=None, pause_combat=False,
                      second_boss=dict(name="曹操", slot=2, hp_pixels=1056))
        self.c[29] = dict(role=22, hp=1056)
        for slot, x in ((29, 230), (36, 180), (37, 185)):
            self.m[slot] = dict(world_x=x, world_y=164, mode=2, vertical_offset=0)
        self.p = self.s["players"]
        for i, weapon, item in ((1, "0x024C", hr.XU_CHU), (2, "0x0243", hr.XU_HUANG)):
            row = dict(slot=1, id=item, count=1)
            self.p[i].update(weapon_id_hint=weapon, panel_closed=True, hud_item_count=1,
                             hud_item_id=item, selected_slot=1, inventory_slot_count=1, item_candidates=[row])
        self.p[1]["item_candidates"].append(dict(slot=2, id=hr.ZHANG_HE, count=1))
        self.p[1]["inventory_slot_count"] = 2
        self.ai = hr.CaoCover()

    def poll(self, f):
        return self.ai.poll(f, self.s, self.c, self.m)

    def test_only_verified_entrance(self):
        for obj, key, wrong in ((self.s, "chapter", 6), (self.s, "phase_byte", 7),
                                (self.s["second_boss"], "slot", 1), (self.c[29], "role", 24),
                                (self.c[29], "hp", 0), (self.p[2], "hud_item_count", 0),
                                (self.p[2], "hud_item_id", "0x023A")):
            with self.subTest(field=key):
                old, obj[key] = obj[key], wrong
                self.assertEqual(self.poll(0), {})
                obj[key] = old
        self.assertEqual({i: k for i, (k, _) in self.poll(1).items()}, {1: pgm.D, 2: pgm.D})

    def test_confirm_shape_and_watch_form(self):
        self.poll(0)
        for i, name, role in ((1, "许褚", 31), (2, "徐晃", 39)):
            row = self.p[i]["item_candidates"].pop(0)
            self.p[i].update(form_hint=name, hud_item_count=0, spent_seals=[dict(row, count=0)])
            self.c[35+i]["role"] = role
        self.assertEqual(self.poll(1)[1][0], 0)
        self.assertFalse(self.ai.wheel)
        for f in range(2, 6):
            self.assertEqual(self.poll(f)[1][0], pgm.DOWN)
        self.assertEqual(self.poll(6)[2][0], pgm.UP | pgm.A)

    def test_one_player_item_menu_does_not_stop_the_other(self):
        self.poll(0)
        self.p[1].update(form_hint="许褚", spent_seals=[dict(slot=1, id=hr.XU_CHU, count=0)])
        self.p[1]["item_candidates"].pop(0)
        self.c[36]["role"] = 31
        self.ai.poll(1, self.s, self.c, self.m, reserved={2})
        pair = self.ai.poll(2, self.s, self.c, self.m, reserved={2})
        self.assertEqual(set(pair), {1})
        self.assertEqual(pair[1][0], pgm.DOWN)

    def test_wu_feather_switch_and_wrong_stack_cancel(self):
        p = self.p[1]
        p.update(weapon_id_hint="0x0261", open_panel="items", panel_closed=False,
                 item_candidates=[dict(slot=1, id="0x022E", count=1),
                                  dict(slot=2, id=hr.ZHANG_HE, count=2)],
                 panel_slots=[dict(slot=2, id=hr.ZHANG_HE, count=2, direction=3, selected=False)])
        self.assertEqual(self.poll(0)[1][0], pgm.DOWN | pgm.RIGHT)
        p["item_candidates"][1]["count"] = 1
        for f in range(1, 9):
            self.assertEqual(self.poll(f)[1][0], 0)
        self.assertEqual(self.poll(9)[1][0], pgm.C)


if __name__ == "__main__":
    unittest.main()
