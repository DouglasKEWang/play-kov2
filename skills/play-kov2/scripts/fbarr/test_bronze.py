"""Offline tests for the three-seat armor lesson. No emulator or display required."""
from contextlib import redirect_stderr, redirect_stdout
from hashlib import sha256
import io
import json
import struct
import unittest
from unittest.mock import Mock, patch

if __package__:
    from . import bronze
else:
    import bronze


def sample(f):
    hp = {12112: 528, 13264: 377, 13869: 375, 16119: 62, 16659: 0}
    boss = {"hp_pixels": hp[f], "hp_width": 528} if f in hp else None
    gear = {"id": "0x0269", "count": 1}
    players = {}
    for n, char, item in ((1, 5, "0x022C"), (2, 11, "0x022A"), (3, 1, "0x022B")):
        owns = (f >= 17213, 17103 <= f <= 17123, f >= 17048)[n-1]
        panel = (f == 17233, f == 17123, f in (17068, 17103, 17233))[n-1]
        bag = [{"id": item, "count": 4 if n == 3 else 3}]
        if n == 2 and f >= 17048:
            bag.append({"id": "0x022C", "count": 1})
        players[n] = {"character_id": char, "item_candidates": bag,
                      "lives_with_current": 1 if f >= 13264 and n == 1 else 2,
                      "equipment_candidates": [gear] if owns else [],
                      "open_panel": "armor" if panel else None,
                      "panel_slots": [dict(gear, selected=True)] if panel else []}
    ground = {16950: [(183, 195), (305, 205)], 17001: [(167, 195), (305, 205)],
              17048: [(167, 180)], 17068: [(167, 180)], 17161: [(287, 205)]}
    return {"chapter": 1, "players": players, "boss": boss,
            "drops": [{"item_id": "0x0269", "center_x": x, "lane_y": y} for x, y in ground.get(f, [])]}


class Recorder:
    frame, region, fps = 5924, 0, 60

    def __init__(self):
        self.inputs = []
        self.override = {}

    def step(self, n, *masks):
        self.inputs.extend([masks]*n)
        self.frame += n

    def ram(self):
        return self.override.get(self.frame, sample(self.frame))


class BronzeTests(unittest.TestCase):
    def setUp(self):
        reader = patch.object(bronze.party.spectate.replay, "read_ram", lambda s: s)
        reader.start()
        self.addCleanup(reader.stop)

    def test_checked_stream_and_final_handoff(self):
        for stride in (None, 1, 4):
            g, seen, stops = Recorder(), [], []
            show = lambda game, keys, cue: seen.append(game.frame)
            end = bronze.play(g, preview=show if stride else None, every=stride or 4,
                              checkpoint=lambda game, rec: stops.append(rec["frame"]))
            self.assertEqual((g.frame, len(g.inputs)), (17233, 11309))
            self.assertEqual(end, sample(17233))
            self.assertEqual(stops, [n for n, _ in bronze.CUES])
            if stride:
                self.assertTrue(set(stops) <= set(seen))
            if stride == 1:
                self.assertEqual(seen, list(range(5925, 17234)))
            packed = b"".join(struct.pack(">4H", *keys) for keys in g.inputs)
            self.assertEqual(sha256(packed).hexdigest(),
                             "bc1992aa4cebe14886bdce2379a93eda7725a7233b1045ba3caa52149f79ab4f")
            self.assertEqual(g.inputs[17123-5924:17127-5924], [(32, 384, 4, 0)]*4)
            self.assertTrue(all(keys[3] == 0 for keys in g.inputs))

    def test_stop_before_unsafe_throw_or_on_wrong_inventory(self):
        for f, mutate in (
            (5924, lambda s: s["players"].update({4: {}})),
            (12112, lambda s: s["boss"].update(hp_width=352)),
            (13264, lambda s: s["players"][1].update(lives_with_current=2)),
            (17048, lambda s: s["players"][2]["item_candidates"].pop()),
            (17123, lambda s: s["players"][2].update(open_panel="items")),
            (17123, lambda s: s["players"][2]["panel_slots"][0].update(selected=False)),
            (17161, lambda s: s["drops"].clear()),
            (17213, lambda s: s["players"][3].update(equipment_candidates=[])),
            (17233, lambda s: s["players"][2]["item_candidates"][0].update(count=2)),
        ):
            with self.subTest(frame=f):
                g = Recorder()
                g.override[f] = sample(f)
                mutate(g.override[f])
                with self.assertRaises(RuntimeError):
                    bronze.play(g)
                self.assertEqual(g.frame, f)

    def test_tape_and_instance_validation(self):
        for row in ([], [True, 0, 0, 0, 0], [0, 0, 0, 0, 0], [1, 1, 0, 0, 0],
                    [1, 0, 0, 0, 64], [1, 0, 1024, 0, 0], [2000, 0, 0, 0, 0], [1, 0, 0, 0, 0]):
            with patch.object(bronze.Path, "read_text", return_value=json.dumps([row])):
                g = Recorder()
                with self.assertRaises(ValueError):
                    bronze.play(g)
                self.assertFalse(g.inputs)
        g = Recorder()
        g.frame = 5948
        with self.assertRaises(ValueError):
            bronze.play(g)
        self.assertFalse(g.inputs)

    def test_viewer_starts_before_transfer_and_closes(self):
        view = Mock()
        view._stops = set()
        g = Recorder()
        args = ["local", "--watch", "--start-at", "17123", "--paused", "--speed", "0.25"]
        with patch.object(bronze.party, "PartyViewer", return_value=view) as viewer, \
             patch.object(bronze.party, "PGM") as pgm, patch.object(bronze.party, "start") as start, \
             patch.object(view, "preview", new=lambda *values: None), redirect_stdout(io.StringIO()):
            pgm.return_value.__enter__.return_value = g
            bronze.main(args)
            start.assert_called_once_with(g, 3, preview=view.preview, every=1)
        self.assertEqual(viewer.call_args.kwargs["lesson"].end, 17233)
        self.assertEqual(viewer.call_args.kwargs["start_at"], 17123)
        self.assertTrue(viewer.call_args.kwargs["paused"])
        self.assertIn(17161, view._stops)
        view.finish.assert_called_once()
        view.close.assert_called_once()

    def test_cli_rejects_unknown_or_out_of_range_options(self):
        for flags in (["--paused"], ["--start-at", "17123"], ["--watch", "--start-at", "17234"],
                      ["--watch", "--start-at", "-1"], ["--players", "4"]):
            with redirect_stderr(io.StringIO()), self.assertRaises(SystemExit):
                bronze._args(["local"]+flags)


if __name__ == "__main__":
    unittest.main()
