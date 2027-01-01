"""Include the repository-only Wu route checks in the maintainer test run."""
from pathlib import Path
import sys
import unittest


ROOT = Path(__file__).resolve().parents[1]
CONTROLLER = ROOT / "skills" / "play-kov2" / "scripts" / "fbarr"


def load_tests(loader, tests, pattern):
    # The route tests share fixtures with the portable fbarr tests. Keep the
    # original loader's discovery root intact for the rest of tools/.
    sys.path.insert(0, str(CONTROLLER))
    return unittest.TestLoader().discover(str(ROOT / "tests" / "duo"))


if __name__ == "__main__":
    unittest.main()
