"""Tests communs du tri d'un jeu d'entraînement. Une ligne annotée en entrée, une conversation ou un refus en sortie."""
import collections
import json
import os
import pathlib
import shlex
import subprocess
import tempfile
import unittest

SOLUTION = pathlib.Path(os.environ.get("SOLUTION", pathlib.Path(__file__).parents[1] / "solution/python3"))
DONNEES = pathlib.Path(__file__).parents[1] / "donnees"
COMMANDE = shlex.split(subprocess.run(["make", "-s", "commande"], cwd=SOLUTION, capture_output=True, text=True, check=True).stdout)
CODES = ["S1", "S2", "R1", "R2", "R3", "A1", "A2", "P1", "P2", "C1", "B1", "N0"]


def ex(ligne="prod-web1 kernel: eth0: Link is Down", code="R2", cible="eth0", urgence="high", **suite):
    return {"ligne": ligne, "fiche": {"code": code, "target": cible, "urgency": urgence}, **suite}


class Trier(unittest.TestCase):
    def brut(self, texte, test=None, code=0, **reglages):
        with tempfile.TemporaryDirectory() as d:
            env = {k: v for k, v in os.environ.items() if k not in ("TEST", "MAX", "MIN")} | reglages
            if test is not None:
                chemin = pathlib.Path(d) / "test.jsonl"
                chemin.write_text(test if isinstance(test, str) else "".join(json.dumps(x) + "\n" for x in test), encoding="utf-8")
                env["TEST"] = str(chemin)
            r = subprocess.run(COMMANDE, input=texte, capture_output=True, cwd=SOLUTION, env=env, timeout=60)
        self.assertEqual(r.returncode, code, r.stderr.decode()[-2000:])
        return [json.loads(x) for x in r.stdout.decode().split("\n") if x]

    def lancer(self, exemples, *a, **k):
        return self.brut("".join((x if isinstance(x, str) else json.dumps(x, ensure_ascii=False)) + "\n" for x in exemples).encode(), *a, **k)

    def une(self, e, *a, **k):
        return self.lancer([e], *a, **k)[0]

    def refuse(self, e, code):
        self.assertEqual(self.une(e), {"ligne": 1, "refus": code})

    def test_une_conversation(self):
        r = self.une(ex())
        self.assertEqual(r["messages"], [
            {"role": "system", "content": "Sort one server log line. Reply with one JSON object only."},
            {"role": "user", "content": "prod-web1 kernel: eth0: Link is Down"},
            {"role": "assistant", "content": '{"code": "R2", "target": "eth0", "urgency": "high"}'}])
        self.assertEqual((r["ligne"], r["tournure"], set(r)), (1, "kernel: {c}: link is down", {"ligne", "part", "tournure", "messages"}))

    def test_json(self):
        for x in ("{", "[1]", '"texte"', "null", "3", ""):
            self.refuse(x, "json")

    def test_champ(self):
        f = ex()["fiche"]
        for e in ({"fiche": f}, {"ligne": "a b"}, ex(ligne=""), ex(ligne=3), ex(ligne="sansmachine"), ex(cible=""), ex(cible=None), ex(code=3),
                  {"ligne": "a eth0", "fiche": []}, {"ligne": "a eth0", "fiche": {**f, "team": "x"}}, {"ligne": "a eth0", "fiche": {"code": "R2", "target": "eth0"}},
                  ex(ligne="prod-a eth0\tdown"), ex(ligne="prod-a eth0 \x7f")):
            self.refuse(e, "champ")

    def test_champs_en_plus_autour(self):
        self.assertIn("messages", self.une(ex(auteur="alice")))

    def test_code(self):
        self.refuse(ex(code="DISK"), "code")
        self.refuse(ex(code="r2"), "code")

    def test_urgence(self):
        self.refuse(ex(urgence="low"), "urgence")
        self.refuse(ex("test-web1 kernel: eth0: Link is Down"), "urgence")
        self.refuse(ex("prod-web1 systemd: Started nginx.service.", "N0", "nginx", "high"), "urgence")
        self.refuse(ex("production-a kernel: eth0: Link is Down"), "urgence")   # « prod- », avec le tiret.
        self.assertIn("messages", self.une(ex("prod-web1 systemd: Started nginx.service.", "N0", "nginx", "none")))

    def test_cible_inventee(self):
        self.refuse(ex("prod-ldap4 sshd: User carol not allowed", "A1", "charlene"), "cible")
        self.refuse(ex("prod-ldap4 sshd: User carol not allowed", "A1", "Carol"), "cible")

    def test_la_machine_n_est_pas_une_cible(self):
        self.refuse(ex("prod-web1 sshd: refused", "A1", "web1"), "cible")

    def test_secret(self):
        for s in ("password=hunter2", "PassWord=x", "token=abc", "Authorization: Bearer ey", "api_key=1", "secret=1", "passwd=1"):
            self.refuse(ex(f"prod-app3 app: 10.0.4.12 timed out {s}", "R3", "10.0.4.12"), "secret")
        self.assertIn("messages", self.une(ex("prod-app3 sshd: failed password for alice", "A1", "alice")))

    def test_ordre_des_controles(self):
        self.refuse(ex(code="X", urgence="rien", cible="absente"), "code")
        self.refuse(ex(urgence="rien", cible="absente"), "urgence")
        self.refuse(ex("prod-a app: token=1", cible="absente"), "cible")

    def test_tournure(self):
        """La machine, la cible et les nombres s'effacent. Le reste passe en minuscules, sans toucher aux accents."""
        t = lambda *a: self.une(ex(*a))["tournure"]
        self.assertEqual(t("prod-a kernel: Killed process 4242 (Java) JAVA", "P1", "Java"), "kernel: killed process 0 ({c}) java")
        self.assertEqual(t("prod-a sshd: Bob, Bob from 10.0.4.12 port 22x7", "A1", "Bob"), "sshd: {c}, {c} from 0.0.0.0 port 0x0")
        self.assertEqual(t("prod-a app: ÉCHEC de été", "P2", "été"), "app: Échec de {c}")
        self.assertEqual(t("prod-a  deux espaces eth0", "R2", "eth0"), " deux espaces {c}")
        self.assertEqual(t("prod-a aaa down", "R2", "aa"), "{c}a down")

    def test_doublon(self):
        r = self.lancer([ex(), ex(), ex("prod-web2 kernel: eth0: Link is Down")])
        self.assertEqual(r[1], {"ligne": 2, "refus": "doublon"})
        self.assertIn("messages", r[2])

    def test_contradiction(self):
        """La même tournure ne peut pas avoir deux codes : le modèle apprendrait à tirer à pile ou face."""
        r = self.lancer([ex(), ex("test-db2 kernel: eth1: Link is Down", "R3", "eth1", "low"), ex("test-db2 kernel: eth1: Link is Down", "R2", "eth1", "low")])
        self.assertEqual(r[1], {"ligne": 2, "refus": "contradiction"})
        self.assertIn("messages", r[2])                              # Une ligne refusée ne laisse aucune trace.

    def test_un_refus_ne_compte_pas(self):
        r = self.lancer([ex(urgence="low"), ex()])
        self.assertIn("messages", r[1])

    def test_trop(self):
        r = self.lancer([ex(f"prod-web{i} kernel: eth0: Link is Down") for i in range(5)], MAX="3")
        self.assertEqual([x.get("refus") for x in r[:5]], [None, None, None, "trop", "trop"])

    def test_vingt_par_defaut(self):
        r = self.lancer([ex(f"prod-web{i} kernel: eth0: Link is Down") for i in range(25)])
        self.assertEqual((r[-1]["bilan"]["gardees"], r[-1]["bilan"]["refus"]), (20, {"trop": 5}))

    def test_fuite(self):
        """La tournure est dans le test, avec un autre nom et une autre machine. C'est quand même une fuite."""
        test = [ex("dev-ci1 kernel: ens18: Link is Down", "R2", "ens18", "low")]
        self.assertEqual(self.une(ex(), test), {"ligne": 1, "refus": "fuite"})
        self.assertIn("messages", self.une(ex("prod-web1 kernel: eth0: carrier lost"), test))

    def test_fuite_avant_doublon(self):
        r = self.lancer([ex(), ex()], [ex()])
        self.assertEqual([x.get("refus") for x in r[:2]], ["fuite", "fuite"])

    def test_test_illisible(self):
        self.assertEqual(self.brut(b"", TEST="/nulle/part", code=2), [])
        self.assertEqual(self.lancer([ex()], "{pas du json\n", code=2), [])
        self.assertEqual(self.lancer([ex()], '{"ligne": "a b"}\n', code=2), [])

    def test_reglage_illisible(self):
        self.brut(b"", MAX="beaucoup", code=2)

    def test_une_tournure_d_un_seul_cote(self):
        """Chaque tournure va d'un seul côté, le même dans tous les langages : FNV-1a, une sur cinq en validation."""
        def cote(t):
            h = 0x811C9DC5
            for o in t.encode():
                h = (h ^ o) * 0x01000193 % 2**32
            return "validation" if h % 5 == 0 else "entrainement"
        mots = ["down", "lost", "off", "gone", "éteint", "cut", "dead", "out", "bad", "low", "ko", "hs"]
        r = self.lancer([ex(f"prod-web{i} kernel: eth0 {m}") for m in mots for i in (1, 2)])
        parts = collections.defaultdict(set)
        for x in r[:-1]:
            self.assertEqual(x["part"], cote(x["tournure"]))
            parts[x["part"]].add(x["tournure"])
        self.assertEqual(len(parts), 2)
        self.assertFalse(parts["validation"] & parts["entrainement"])

    def test_guillemets(self):
        r = self.une(ex('prod-a app: file "a\\b" missing <&> \u2028', "P2", '"a\\b" missing <&> \u2028'))
        self.assertEqual(r["messages"][2]["content"], '{"code": "P2", "target": "\\"a\\\\b\\" missing <&> \u2028", "urgency": "high"}')
        self.assertEqual(json.loads(r["messages"][2]["content"])["target"], '"a\\b" missing <&> \u2028')

    def test_ordre_des_cles(self):
        r = self.une({"fiche": {"urgency": "high", "target": "eth0", "code": "R2"}, "ligne": "prod-a kernel: eth0 down"})
        self.assertEqual(r["messages"][2]["content"], '{"code": "R2", "target": "eth0", "urgency": "high"}')

    def etat(self, tournures, par, **k):
        cibles = {c: ex("test-a", c, f"cible{c.lower()}", "none" if c == "N0" else "low") for c in CODES}
        lignes = []
        for c in CODES:
            for t in tournures(c):
                for i in range(par):
                    lignes.append({"ligne": f"test-m{i} app: {t} cible{c.lower()}", "fiche": cibles[c]["fiche"]})
        return self.lancer(lignes, **k)[-1]["bilan"]

    def test_etats(self):
        nom = lambda c: "abcdefghijkl"[CODES.index(c)] * 3            # Pas de chiffre : « s1 un » et « s2 un » seraient la même tournure.
        varies = lambda c: [f"{nom(c)} {m}" for m in ("un", "deux", "trois", "quatre", "cinq", "six", "sept", "huit")]
        self.assertEqual(self.brut(b"")[-1]["bilan"]["etat"], "vide")
        self.assertEqual(self.etat(varies, 4)["etat"], "pret")
        self.assertEqual(self.etat(varies, 1)["etat"], "insuffisant")
        self.assertEqual(self.etat(varies, 1, MIN="4")["etat"], "pret")
        self.assertEqual(self.etat(lambda c: varies(c) if c != "B1" else [], 4)["etat"], "insuffisant")
        b = self.etat(lambda c: varies(c) if c != "B1" else varies(c)[:2], 15)
        self.assertEqual((b["etat"], b["codes"]["B1"]["tournures"] < 3, b["codes"]["B1"]["exemples"] >= 10), ("monotone", True, True))

    def test_bilan(self):
        b = self.lancer([ex(), "{", ex(), ex("prod-a kernel: eth0 lost")])[-1]["bilan"]
        self.assertEqual((b["lues"], b["gardees"], b["entrainement"] + b["validation"], b["refus"]), (4, 2, 2, {"json": 1, "doublon": 1}))
        self.assertEqual(list(b["codes"]), CODES)

    def test_utf8_abime(self):
        r = self.brut(b'{"ligne": "prod-a \xff eth0", "fiche": {}}\n')
        self.assertIn(r[0]["refus"], ("json", "champ"))

    def test_demi_caractere(self):
        """Une moitié de caractère, que JSON permet d'écrire. On peut la refuser ou la remplacer, pas s'arrêter."""
        self.assertEqual(self.brut(b'{"ligne": "prod-a \\ud800 eth0", "fiche": {"code": "R2", "target": "eth0", "urgency": "high"}}\n')[-1]["bilan"]["lues"], 1)

    def test_derniere_ligne_sans_retour(self):
        self.assertEqual(self.brut(json.dumps(ex()).encode())[-1]["bilan"]["gardees"], 1)

    def test_donnees_du_chapitre(self):
        """Le fichier brut de l'atelier. Le compte est le même dans les six langages."""
        b = self.brut((DONNEES / "brut.jsonl").read_bytes(), (DONNEES / "test.jsonl").read_text(encoding="utf-8"))[-1]["bilan"]
        self.assertEqual((b["lues"], b["gardees"], b["entrainement"], b["validation"], b["etat"]), (608, 498, 373, 125, "pret"))
        self.assertEqual(b["refus"], {"cible": 9, "urgence": 11, "fuite": 12, "doublon": 15, "code": 7, "contradiction": 12, "trop": 42, "champ": 1, "secret": 1})
        self.assertEqual(b["codes"]["C1"], {"exemples": 28, "tournures": 9})


if __name__ == "__main__":
    unittest.main()
