"""Tests for configuration and seat selection. No game assets or host needed."""
import io
import json
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path
from unittest.mock import patch

if __package__:
    from . import challenge
else:
    import challenge


class Command(unittest.TestCase):
    def cli(self, *argv):
        out = io.StringIO()
        with redirect_stdout(out):
            status = challenge.main(list(argv))
        return status, json.loads(out.getvalue())

    def test_four_seats_are_independent(self):
        self.assertEqual(challenge.seats_for(4, "4, 1,2"), (4, 1, 2))
        self.assertEqual(challenge.seats_for(1, None), (1,))
        self.assertEqual(challenge.seats_for(3, None), (1, 2, 3))
        for seats in ["1,1", "", "0", "1,4", "2,3,", "12", "true"]:
            with self.assertRaises(ValueError):
                challenge.seats_for(3, seats)

    def test_check_never_starts_the_emulator(self):
        with patch.object(challenge, "paths", return_value=(None, None)), patch.object(challenge.pgm, "PGM") as ctor:
            for n in (1, 2, 3, 4):
                code, msg = self.cli("--players", str(n))
                self.assertEqual(code, 0)
                self.assertEqual(msg["seats"], list(range(1, n+1)))
                self.assertFalse(msg["run"])
                self.assertEqual(msg["bosses"], 20)
            ctor.assert_not_called()

    def test_disallow_wrong_side_effects(self):
        with patch.object(challenge, "paths") as paths:
            for argv in (("--players", "3", "--counter"), ("--counter", "--seats", "1"),
                         ("--counter", "--double"), ("--frames", "0"), ("--frames", "1801")):
                code, msg = self.cli("--run", *argv)
                self.assertEqual(code, 2)
                self.assertIn("error", msg)
            paths.assert_not_called()

    def test_old_host_errors_before_any_inputs(self):
        with tempfile.TemporaryDirectory() as home:
            folder = Path(home)
            (folder/"build.json").write_text(json.dumps({"features": ["duo-motion-v2"]}), "ascii")
            exe = folder / "kov2pgm.exe"
            with patch.object(challenge.play, "paths", return_value=(folder, exe)), patch.object(challenge.pgm, "PGM") as ctor:
                code, msg = self.cli("--run", "--exe", str(exe))
                self.assertEqual(code, 2)
                self.assertIn("party-motion-v1", msg["error"])
                ctor.assert_not_called()


if __name__ == "__main__":
    unittest.main()
