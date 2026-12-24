"""Lance les tests de vue.mjs, écrits en JavaScript, et vérifie que la page n'écrit jamais de HTML venu d'ailleurs."""
import pathlib
import subprocess
import unittest

ICI = pathlib.Path(__file__).resolve().parent


class Page(unittest.TestCase):
    def test_vue(self):
        r = subprocess.run(["node", "--test", ICI / "test_vue.mjs"], capture_output=True, text=True, timeout=120)
        self.assertEqual(r.returncode, 0, r.stdout)

    def test_aucun_html_venu_d_ailleurs(self):
        code = (ICI / "page.mjs").read_text("utf-8")
        for danger in ("innerHTML", "outerHTML", "insertAdjacentHTML", "document.write", "eval("):
            self.assertNotIn(danger, code)


if __name__ == "__main__":
    unittest.main()
