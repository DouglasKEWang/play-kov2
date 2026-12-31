"""Wu treasure-room checks with either Sun Quan and both chest layouts."""
import unittest
from unittest.mock import patch

if __package__:
    from . import solo_hold as hold
    from .pgm import A, UP, DOWN, LEFT, RIGHT
    from .solo_counsel import Counsel
else:
    import solo_hold as hold
    from pgm import A, UP, DOWN, LEFT, RIGHT
    from solo_counsel import Counsel


def room(index=8):
    role = {8: 9, 17: 20, 5: 5}[index]
    player = dict(character_id=index, position_valid=True, lives_with_current=2, panel_closed=True,
                  hp_pixels=104, center_x=124, lane_y=165, inventory_slot_count=0, item_candidates=[],
                  weapon_id_hint=hold.SPEAR)
    s = dict(chapter_signal=4, phase_byte=18, section_signal=3, timer_hint=37,
             camera=dict(x=0, y=31), players={1: player},
             sprites=[(190, 147, 48, 25, 8, 0, 0x779F93)])
    c = {36: dict(role=role, form=role, hp=104)}
    m = {36: dict(world_x=124, world_y=196, mode=2, vertical_offset=0)}
    return s, c, m


def staff():
    return dict(item_id=hold.STAFF, center_x=124, lane_y=165, kind="weapon")


class Treasure(unittest.TestCase):
    def test_no_staff_mission_still_recognizes_the_cabin_exit(self):
        for hero in (8, 17):
            s, c, m = room(hero)
            controller = hold.Hold()
            s.update(drops=[staff()])
            for f in range(8):
                self.assertIsNone(controller.decide(f, s, c, m, seek_staff=False))
            s.update(phase_byte=5, timer_hint=9, camera=dict(x=1049, y=27), wu_ship=dict(area="cabin"))
            m[36].update(world_x=1310, world_y=175)
            c[33] = dict(role=59, hp=55)
            m[33] = dict(world_x=1045, world_y=204, mode=2)
            self.assertEqual(controller.decide(8, s, c, m, seek_staff=False)[0], RIGHT | UP)

    def test_small_and_large_lids_and_moving_camera(self):
        s, c, m = room()
        self.assertEqual(hold._left_lid(s), (214, 195))
        s.update(camera=dict(x=48, y=18), sprites=[(135, 154, 64, 32, 8, 0, 0x779E43)])
        self.assertEqual(hold._left_lid(s), (215, 195))
        for row in ((175, 154, 64, 32, 8, 0, 0x779E43),
                    (135, 156, 64, 32, 8, 0, 0x779E43),
                    (135, 154, 64, 32, 7, 0, 0x779E43),
                    (135, 154, 64, 32, 8, 0, 0x77A066)):
            s.update(sprites=[row])
            self.assertIsNone(hold._left_lid(s))

    @patch.object(hold.reactions, "face_left", return_value=False)
    def test_open_towards_the_right_and_wait_for_actual_drop(self, _):
        for index in (8, 17):
            s, c, m = room(index)
            q = hold.Hold()
            moves = [q.decide(f, s, c, m) for f in range(12)]
            self.assertEqual(moves[:3], [None]*3)
            self.assertEqual([v[0] for v in moves[3:]], [DOWN]*2+[DOWN | RIGHT]*2+[RIGHT | A]*4+[0])
            s.update(drops=[staff()])
            self.assertEqual(q.decide(12, s, c, m)[0], 0)
            self.assertEqual(q.decide(16, s, c, m)[0], A)
            s["players"][1].update(inventory_slot_count=1,
                                   item_candidates=[dict(slot=1, id=hold.STAFF, count=1)])
            self.assertIsNone(q.decide(17, s, c, m))
            s.update(drops=[])
            self.assertIsNone(q.decide(18, s, c, m))

    def test_turn_back_if_the_lamp_room_reappears_after_the_tigers(self):
        s, c, m = room(5)
        q = hold.Hold()
        self.assertIsNone(q.decide(0, s, c, m))
        s.update(phase_byte=5, timer_hint=9, camera=dict(x=1049, y=27), wu_ship=dict(area="cabin"))
        m[36].update(world_x=1310, world_y=175)
        self.assertIsNone(hold.Hold().decide(1, s, c, m))
        self.assertEqual(q.decide(1, s, c, m)[0], RIGHT | UP)
        c[33] = dict(role=59, hp=55)
        m[33] = dict(world_x=1045, world_y=204, mode=2)
        self.assertEqual(q.decide(2, s, c, m)[0], RIGHT | UP)
        m[33]["world_x"] += 15
        self.assertIsNone(q.decide(3, s, c, m))
        m[33]["world_x"] = 1045
        s.update(edge_attacks=[{}])
        self.assertIsNone(q.decide(4, s, c, m))

    def test_full_pack_clipping_wrong_character_and_time_limit_do_not_chase(self):
        for change in ("owner", "hp", "time", "boss", "full", "ally", "busy", "lost", "coin",
                       "panel", "uncertain", "edge", "clip", "mode", "time_zero", "missing"):
            s, c, m = room(5 if change == "owner" else 8)
            q = hold.Hold()
            s.update(sprites=[], drops=[staff()])
            p = s["players"][1]
            if change == "hp":
                c[36]["hp"] = 0
            if change == "time":
                s["timer_hint"] = 5
            if change == "time_zero":
                s["timer_hint"] = 0
            if change == "boss":
                s["boss"] = dict(name="甘宁")
            if change == "full":
                p.update(inventory_slot_count=8,
                         item_candidates=[dict(id=str(i), slot=i, count=1) for i in range(1, 9)])
            if change == "ally":
                c[36]["form"] = 29
            if change == "lost":
                p.pop("center_x")
            if change == "coin":
                s["drops"][0]["kind"] = "score"
            if change == "panel":
                p["open_panel"] = "items"
            if change == "uncertain":
                p["inventory_slot_count"] = 1
            if change == "edge":
                s["edge_attacks"] = [{}]
            if change == "clip":
                p["position_valid"] = False
            if change == "mode":
                s["players"][2] = {}
            if change == "missing":
                m[36].pop("world_y")
            for f in range(6):
                self.assertIsNone(q.decide(f, s, c, m, busy=change == "busy"), change)

    def test_no_pickup_through_a_close_tiger(self):
        s, c, m = room()
        q = hold.Hold()
        s.update(sprites=[], drops=[staff()])
        c[28] = dict(hp=31, role=69)
        m[28] = dict(m[36], world_x=177)
        self.assertIsNone(q.decide(1, s, c, m))
        m[28]["world_x"] = 369
        self.assertEqual(q.decide(2, s, c, m)[0], 0)
        s["drops"][0]["center_x"] = 310
        self.assertIsNone(q.decide(3, s, c, m))

    def test_departed_sailor_is_not_a_new_tiger(self):
        s, c, m = room()
        c[33] = dict(role=59, hp=55)
        m[33] = dict(world_x=1045, world_y=204, mode=2, vertical_offset=0)
        counsel = Counsel()
        counsel.room_slots = {}
        counsel._actors(dict(s, phase_byte=5), c, m, update=True)
        self.assertNotIn(33, counsel.ship_actors(s, c, m))
        m[33]["world_x"] -= 1
        self.assertIn(33, counsel.ship_actors(s, c, m))
        m[33]["world_x"] += 1
        s.update(enemies=[dict(slot=6)])
        self.assertIn(33, counsel.ship_actors(s, c, m))
