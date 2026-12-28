"""Single-seat selection is independent of the decision to throw."""
import unittest

if __package__:
    from .test_live_chain import scene
    from .solo_lotus import C, LOTUS, UP, LotusApproach
else:
    from test_live_chain import scene
    from solo_lotus import C, LOTUS, UP, LotusApproach


def encounter():
    s, c, m, p, e = scene(8, gap=625, target=39)
    p.update(weapon_id_hint="0x0253", inventory_slot_count=2,
             hud_item_id="0x0226", hud_item_count=2, selected_slot=2,
             item_candidates=[dict(slot=1, id=LOTUS, count=5), dict(slot=2, id="0x0226", count=2)],
             panel_closed=True, gauge_full=1)
    s.update(enemies=[], boss=dict(slot=1, name="徐晃"), chapter=5, chapter_signal=5,
             section_signal=1, timer_hint=36, pause_combat=False)
    m[28].update(mode=1)
    return s, c, m, p


def clear(ai, s, c, m):
    for f in range(-12, 0):
        assert ai.decide(f, s, c, m) is None
    return ai.decide(0, s, c, m)


class BeforeCharge(unittest.TestCase):
    def test_preview_closes_without_throwing(self):
        s, c, m, p = encounter()
        ai = LotusApproach()
        self.assertEqual(clear(ai, s, c, m)[0], C)
        p.update(open_panel="items", panel_closed=False,
                 panel_slots=[dict(id=LOTUS, count=5, selected=True)])
        for f in range(1, 13):
            self.assertEqual(ai.decide(f, s, c, m)[0], 0)
        self.assertEqual(ai.decide(13, s, c, m)[0], C)
        p.update(selected_slot=1, open_panel=None, panel_closed=True,
                 hud_item_id=LOTUS, hud_item_count=5)
        for f in range(14, 22):
            self.assertEqual(ai.decide(f, s, c, m)[0], 0)
        self.assertIsNone(ai.decide(22, s, c, m))

    def test_no_menu_during_a_fight_or_with_unknown_supplies(self):
        for delta in (dict(edge_attacks=[{}]), dict(enemies=[{}]), dict(hit_lanes=[1]),
                      dict(timer_hint=10), dict(drops=[{}]), dict(transition=True), dict(boss=None),
                      dict(section_signal=0), dict(phase_byte=4), dict(players={2: {}})):
            s, c, m, p = encounter()
            self.assertIsNone(clear(LotusApproach(), dict(s, **delta), c, m))
        for field, value in (("character_id", 16), ("gauge_full", 0), ("weapon_id_hint", None),
                             ("inventory_slot_count", 3), ("lives_with_current", 0), ("form_hint", 26)):
            s, c, m, p = encounter()
            p[field] = value
            self.assertIsNone(clear(LotusApproach(), s, c, m))

    def test_new_threat_or_changed_stack_shuts_down_wheel(self):
        for change in ("enemy", "slot", "stock", "time", "gap", "hp"):
            s, c, m, p = encounter()
            ai = LotusApproach()
            self.assertEqual(clear(ai, s, c, m)[0], C)
            p.update(open_panel="items", panel_closed=False)
            if change == "enemy":
                c[30], m[30] = dict(role=47, hp=40), dict(m[36])
            elif change == "slot":
                s["boss"]["slot"] = 2
            elif change == "stock":
                p["item_candidates"][0]["count"] = 4
            elif change == "hp":
                c[36]["hp"] -= 1
            self.assertEqual(ai.decide(99 if change == "time" else 2 if change == "gap" else 1, s, c, m)[0], C)
            self.assertIsNone(ai.menu)

    def test_align_while_far_and_release_before_cast(self):
        s, c, m, p = encounter()
        ai = LotusApproach()
        s.update(section_signal=2, sprites=[(376, 100, 64, 80, 7, 1, 2)])
        p.update(center_x=409, hud_item_id=LOTUS, selected_slot=1, hud_item_count=5)
        m[36].update(world_x=2013, world_y=201)
        m[28].update(mode=2, world_x=1600, world_y=162)
        self.assertEqual(ai.decide(0, s, c, m)[0], UP)
        m[36].update(world_y=165)
        self.assertEqual(ai.decide(1, s, c, m)[0], 0)
        m[28].update(mode=3, world_x=1910)
        self.assertEqual(ai.decide(2, s, c, m)[0], 0)
        m[28].update(world_x=1916)
        self.assertIsNone(ai.decide(3, s, c, m))
        m[28].update(world_x=1600)
        self.assertIsNone(ai.decide(4, s, c, m))


if __name__ == "__main__":
    unittest.main()
