"""L'empreinte de l'API : stable quand rien ne bouge, différente dès qu'une réponse peut changer."""
import json
import os
import pathlib
import re
import shutil
import subprocess
import sys
import tempfile
import threading
import unittest
import urllib.request

ICI = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(ICI))
from assistant import versions, web  # noqa: E402


class Versions(unittest.TestCase):
    def test_reglages(self):
        base = {"LLM_MODEL": "a", "RECHERCHE_URL": "http://un", "LLM_API_KEY": "secret-1", "SECRETS": "secret-2"}
        p = versions.pieces(base)
        self.assertEqual(versions.ensemble(p), versions.ensemble(versions.pieces(dict(base))))
        self.assertEqual(versions.changements(p, versions.pieces(base | {"LLM_MODEL": "b"})), ["LLM_MODEL"])
        self.assertEqual(versions.changements(p, versions.pieces(base | {"RECHERCHE_URL": "http://deux"})), [])       # Une adresse déménage, la réponse reste.
        self.assertEqual(versions.changements(p, versions.pieces({k: v for k, v in base.items() if k != "RECHERCHE_URL"})), ["RECHERCHE_URL"])
        self.assertNotIn("secret", json.dumps(p))

    def test_une_consigne_change(self):
        with tempfile.TemporaryDirectory() as d:
            shutil.copytree(ICI / "assistant", pathlib.Path(d) / "assistant")
            lancer = lambda *a: subprocess.run([sys.executable, "-m", "assistant.versions", *a], cwd=d, env=os.environ | {"PYTHONDONTWRITEBYTECODE": "1"}, capture_output=True, text=True, check=True).stdout
            (pathlib.Path(d) / "avant.json").write_text(lancer())
            self.assertIn("rien n'a changé", lancer("avant.json"))
            f = pathlib.Path(d) / "assistant/documents.py"
            f.write_text(f.read_text(encoding="utf-8").replace("Tu réponds aux questions", "Tu réponds gentiment aux questions"), encoding="utf-8")
            self.assertRegex(lancer("avant.json"), r"^\w{12} → \w{12} : documents\.py\n$")

    def test_en_tete(self):
        s = web.creer(None)
        threading.Thread(target=s.serve_forever, daemon=True).start()
        self.addCleanup(s.server_close)
        self.addCleanup(s.shutdown)
        with urllib.request.urlopen(f"http://127.0.0.1:{s.server_port}/sante") as r:
            self.assertRegex(r.headers["X-Empreinte"], re.compile(r"^[0-9a-f]{12}$"))


if __name__ == "__main__":
    unittest.main()
