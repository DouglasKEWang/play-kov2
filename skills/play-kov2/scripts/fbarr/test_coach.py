"""Offline tests for the first-screen co-op drill. No emulator or GUI required."""
import io
import unittest
from contextlib import redirect_stderr
from unittest.mock import Mock, patch

if __package__:
    from . import coach as c
else:
    import coach as c


def item(code=c.FIRE, count=1):
    return dict(id=code, count=count)


def loot(x=104, y=150):
    return dict(center_x=x, lane_y=y, kind="inventory", item_id=c.FIRE)


def enemy(slot, x, y):
    return dict(slot=slot, center_x=x, lane_y=y, xywh=[x-20, y-48, 40, 48])


def scene(n=2):
    players = {}
    for i, (code, _) in enumerate(c.TEAMS[n], 1):
        players[i] = dict(character_id=code, sprite_index=i-1, center_x=100*i, lane_y=150,
                          score=0, position_valid=True, hp_pixels=80, item_candidates=[],
                          lives_with_current=2)
    return dict(chapter=1, section_signal=0, players=players, sprites=[[0]*7 for _ in players],
                enemies=[], drops=[])


class Game:
    region, fps = 0, 60

    def __init__(self, *states):
        self.frame = c.OPEN[len(states[0]["players"])]
        self.states = iter(states)
        self.log = []

    def ram(self):
        return next(self.states)

    def step(self, n, *keys):
        self.log.append((n, *keys))
        self.frame += n


def drill(g, n=2, **options):
    with patch.object(c, "read_ram", lambda r, sprites: r):
        return c.practice(g, n, **options)


class Tactics(unittest.TestCase):
    def test_same_tick_all_seats_no_blind_attack(self):
        for n in c.TEAMS:
            s = scene(n)
            self.assertFalse(c.stop_reason(s, n))
            keys, targets = c.decide(s, 0)
            self.assertEqual(keys[n:], (0,)*(4-n))
            self.assertTrue(all((key & c.RIGHT) and not key & c.A for key in keys[:n]))
            self.assertEqual(targets, (None,)*4)

    def test_separate_lanes_and_facing(self):
        s = scene()
        s["enemies"] = [enemy(1, 145, 150), enemy(2, 146, 150), enemy(3, 500, 150)]
        keys, targets = c.decide(s, 0)
        self.assertEqual(targets, (1, 2, None, None))
        self.assertEqual(keys, (c.A, c.LEFT, 0, 0))
        s["sprites"][1][5] = 1
        self.assertEqual(c.decide(s, 1)[0], (0, c.A, 0, 0))
        s["enemies"] = [enemy(1, 55, 126)]
        self.assertEqual(c.decide(s, 0)[0][0], c.LEFT | c.UP)
        s["enemies"][0]["is_boss"] = True
        self.assertEqual(c.decide(s, 0)[1], (None,)*4)

    def test_score_only_has_one_runner(self):
        s = scene()
        s["enemies"] = [enemy(1, 220, 150)]
        s["drops"] = [dict(loot(), item_id=None, observed_score=8000, kind="score")]
        self.assertFalse(c.stop_reason(s, 2))
        self.assertEqual(c.decide(s, 1)[1], (-1, 1, None, None))
        s["drops"][0]["observed_score"] = 60000
        self.assertTrue(c.stop_reason(s, 2))

    def test_fire_allocates_by_distance_stacks_and_space(self):
        s = scene(4)
        near = loot(104)
        self.assertEqual(c.fire_runner(s, near), 1)
        for p in s["players"].values():
            p["item_candidates"] = [item(str(i)) for i in range(8)]
        self.assertIsNone(c.fire_runner(s, near))
        s["players"][4]["item_candidates"][1] = item(count=4)
        self.assertEqual(c.fire_runner(s, near), 4)
        s["players"][4]["item_candidates"][1] = item(count=9)
        self.assertIsNone(c.fire_runner(s, near))
        s = scene()
        s["players"][1]["item_candidates"] = [item(count=4)]
        self.assertEqual(c.fire_runner(s, loot(150)), 2)
        self.assertEqual(c.fire_runner(s, loot(101)), 1)

    def test_keep_partner_off_button_near_fire(self):
        s = scene()
        s["drops"] = [loot(151)]
        s["enemies"] = [enemy(1, 125, 150)]
        self.assertTrue(c.decide(s, 0)[0][0] & c.A)
        keys, targets = c.decide(s, 0, 2)
        self.assertFalse(keys[0] & c.A)
        self.assertEqual(targets, (1, -2, None, None))
        self.assertEqual(keys[1], c.LEFT)

    def test_protect_unrecognized_events(self):
        for changes in (dict(chapter=2), dict(section_signal=1), dict(prompt="choice"),
                        dict(transition="end"), dict(boss={"hp": 2}), dict(second_boss={"hp": 5}),
                        dict(chests=[{}]), dict(pause_combat=True), dict(players={}),
                        dict(sprites=[]), dict(drops=[{}]), dict(drops=[loot(), loot()])):
            with self.subTest(changes=changes):
                self.assertTrue(c.stop_reason(dict(scene(), **changes), 2, collect_fire=True))
        for changes in (dict(open_panel="items"), dict(character_id=0), dict(sprite_index=-1),
                        dict(hp_pixels=16), dict(lives_with_current=0), dict(center_x=None),
                        dict(position_valid=False), dict(score=None), dict(item_candidates=None)):
            s = scene()
            s["players"][2].update(changes)
            self.assertTrue(c.stop_reason(s, 2))


class Feedback(unittest.TestCase):
    def test_default_pauses_and_opt_in_checks_inventory(self):
        for n in c.TEAMS:
            s, collected = scene(n), scene(n)
            s["drops"] = [loot()]
            self.assertTrue(c.stop_reason(s, n))
            self.assertFalse(c.stop_reason(s, n, collect_fire=True))
            collected["players"][1].update(item_candidates=[item()], score=8000)
            g = Game(scene(n), s, collected)
            output = []
            result = drill(g, n, collect_fire=True, preview=lambda *a: output.append(a[1:]))
            self.assertEqual((result["fire_seat"], result["players"][0]["delta_fire"]), (1, 1))
            self.assertEqual(result["players"][0]["points"], 8000)
            self.assertIn("已拾取", result["reason"])
            self.assertEqual(result["end"]-result["start"], 8)
            self.assertEqual(len(output), 3)
            self.assertEqual(output[0][0], c.NEUTRAL)
            self.assertEqual(output[-1][0], g.log[-1][1:])
            self.assertTrue(all(nframes == c.INTERVAL and len(keys) == 4 for nframes, *keys in g.log))

    def test_missing_fire_and_damage_do_not_claim_success(self):
        first = dict(scene(), drops=[loot()])
        result = drill(Game(first, scene()), collect_fire=True)
        self.assertIn("未确认", result["reason"])
        self.assertEqual(result["players"][0]["delta_fire"], 0)
        hurt = scene()
        hurt["players"][2]["hp_pixels"] -= 4
        hurt["players"][1]["item_candidates"] = [item()]
        result = drill(Game(first, hurt), collect_fire=True)
        self.assertIn("受伤", result["reason"])
        self.assertEqual(result["players"][1]["delta_hp"], -4)

    def test_lost_positions_release_all_and_never_use_stale_stats(self):
        missing = scene()
        missing["players"][1]["position_valid"] = False
        g = Game(scene(), *([missing]*7))
        result = drill(g)
        self.assertIn("位置不明", result["reason"])
        self.assertEqual(result["neutral"], 6)
        self.assertEqual(g.log[1:], [(4, 0, 0, 0, 0)]*6)
        invalid = scene()
        del invalid["players"][1]["item_candidates"]
        g = Game(scene(), missing, scene(), invalid)
        result = drill(g)
        self.assertEqual(result["observed_until"], result["start"] + 8)
        self.assertEqual(result["end"], result["start"] + 12)
        self.assertEqual(result["neutral"], 1)
        self.assertIn("不完整", result["reason"])

    def test_no_step_for_bad_origin_or_wrong_team(self):
        for attr, value in (("frame", 0), ("fps", 59), ("region", 1)):
            g = Game(scene())
            setattr(g, attr, value)
            with self.assertRaises(ValueError):
                drill(g)
            self.assertFalse(g.log)
        for n, frames in ((1, 4), (5, 4), (True, 4), (3, 0), (3, 7), (2, c.LIMIT+4)):
            with self.assertRaises(ValueError):
                c._limits(n, frames)
        g = Game(scene())
        g.step = lambda *a: None
        with self.assertRaises(RuntimeError):
            drill(g)
        g = Game(scene(), scene())
        self.assertIn("帧数", drill(g, frames=4)["reason"])
        self.assertEqual(len(g.log), 1)

    def test_cli_guards_and_cleanup(self):
        with redirect_stderr(io.StringIO()):
            for flag in (["--players", "1"], ["--frames", "3"], ["--speed", "8"], ["--paused"]):
                with self.assertRaises(SystemExit):
                    c.main(["roms", *flag])
        viewer = Mock()
        with patch.object(c, "PGM") as engine, patch.object(c.party, "start") as opening, \
                patch.object(c.party, "PartyViewer", return_value=viewer), \
                patch.object(c, "practice", side_effect=c.spectate.SpectatorClosed()):
            self.assertEqual(c.main(["roms", "--players", "4", "--watch"]), 0)
            opening.assert_called_once_with(engine.return_value.__enter__.return_value, 4)
            engine.return_value.__exit__.assert_called_once()
            viewer.close.assert_called_once()
            viewer.finish.assert_not_called()


if __name__ == "__main__":
    unittest.main()
