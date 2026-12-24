"""Notre équipe et le SDK officiel se comprennent-ils ? Dans les deux sens, contre a2a-sdk 1.4.1."""
import importlib.util
import json
import os
import pathlib
import subprocess
import sys
import unittest

ICI = pathlib.Path(__file__).resolve().parent
PYTHON = ICI / "../solution/python3"
os.environ["SOLUTION"] = str(PYTHON.resolve())                 # Les outils de test de l'atelier servent aussi ici.
spec = importlib.util.spec_from_file_location("communs", ICI / "../tests/test_equipe.py")
communs = importlib.util.module_from_spec(spec)
spec.loader.exec_module(communs)


class Interop(communs.Base):
    def test_client_officiel_contre_notre_agent(self):
        base = self.agent()
        r = subprocess.run([sys.executable, str(ICI / "client_officiel.py"), base, "base"], env=self.env, text=True, capture_output=True, timeout=60)
        self.assertEqual(r.returncode, 0, r.stderr[-1500:])
        self.assertEqual(json.loads(r.stdout), {"etat": "TASK_STATE_COMPLETED", "taches": 1, "annuler_trop_tard": "TaskNotCancelableError",
                                                "rapport": {"service": "base", "cause": "disque", "heure": "02:24:16", "preuve": "02:24:16 plus un octet libre"}})

    def test_notre_superviseur_et_deux_agents(self):
        dossier, port = self.dossier / "officiel", communs.port_libre()
        dossier.mkdir()
        (dossier / "paie.log").write_text(communs.JOURNAUX["paie"] + "\n", encoding="utf-8")
        p = subprocess.Popen([sys.executable, str(ICI / "agent_officiel.py"), str(port)], env=self.env | {"JOURNAUX": str(dossier)})
        self.addCleanup(p.wait)
        self.addCleanup(p.kill)
        officiel = f"http://127.0.0.1:{port}"
        for _ in range(200):
            try:
                communs.urllib.request.urlopen(officiel + "/.well-known/agent-card.json", timeout=5).close()
                break
            except OSError:
                communs.time.sleep(0.05)
        r = communs.Superviseur.conduire(self, [self.agent("notre", ["api", "base"]), officiel], services=["base", "paie"])
        self.assertEqual((r["etat"], r["premiere"], r["rapports"]["paie"]["cause"]), ("complet", "base", "certificat"), r)
        self.assertEqual({e["agent"] for e in r["suivi"]}, {"notre", "officiel"})
        with self.assertRaises(communs.urllib.error.HTTPError) as e:
            self.envoyer(officiel, "paie", jeton="inconnu")
        self.assertEqual(e.exception.code, 401)
        e.exception.close()


if __name__ == "__main__":
    unittest.main()
