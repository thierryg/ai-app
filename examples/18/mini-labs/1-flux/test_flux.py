import pathlib
import subprocess
import unittest

ICI = pathlib.Path(__file__).resolve().parent


class Flux(unittest.TestCase):
    def test_banc(self):
        r = subprocess.run(["node", "--test", "--test-force-exit", ICI / "banc.mjs"], capture_output=True, text=True, timeout=60)
        self.assertEqual(r.returncode, 0, r.stdout[-3000:])


if __name__ == "__main__":
    unittest.main()
