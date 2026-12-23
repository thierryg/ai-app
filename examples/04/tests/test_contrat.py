"""Contrat commun : BPE, attention, échantillonnage. SOLUTION désigne le dossier de l'implémentation."""
import json
import math
import os
import pathlib
import shlex
import subprocess
import unittest

SOLUTION = os.environ["SOLUTION"]
COMMANDE = shlex.split(subprocess.run(["make", "-s", "commande"], cwd=SOLUTION, text=True,
                                      capture_output=True, check=True).stdout)
FABLES = (pathlib.Path(__file__).parents[1] / "donnees/fables.txt").read_text()[:4000]
SCORES = [3.0, 2.0, 1.0, 0.0, -2.0]


def lancer(**demande):
    return subprocess.run(COMMANDE, cwd=SOLUTION, input=json.dumps(demande), capture_output=True, text=True, timeout=60)


class Contrat(unittest.TestCase):
    def demander(self, champ, **demande):
        r = lancer(**demande)
        self.assertEqual(r.returncode, 0, r.stderr)
        return json.loads(r.stdout)[champ]

    def proches(self, obtenu, attendu):
        self.assertEqual(len(obtenu), len(attendu))
        for a, b in zip(obtenu, attendu):
            self.assertAlmostEqual(a, b, places=9)

    def distribution(self, scores=SCORES, temperature=1.0, top_k=0, top_p=1.0):
        return self.demander("probabilites", commande="distribution", scores=scores, temperature=temperature, top_k=top_k, top_p=top_p)

    # Tokeniseur
    def test_premieres_fusions(self):
        fusions = self.demander("fusions", commande="entrainer", texte="relire relier relire", nombre=3)
        self.assertEqual(fusions, [[114, 101], [108, 105], [256, 257]])      # r+e, l+i, re+li

    def test_egalite_departagee_par_la_plus_petite_paire(self):
        self.assertEqual(self.demander("fusions", commande="entrainer", texte="xyxy abab", nombre=1), [[97, 98]])

    def test_arret_quand_rien_ne_se_repete(self):
        self.assertEqual(self.demander("fusions", commande="entrainer", texte="abc", nombre=10), [])
        self.assertEqual(self.demander("fusions", commande="entrainer", texte="", nombre=10), [])

    def test_paires_qui_se_chevauchent(self):
        self.assertEqual(self.demander("jetons", commande="encoder", texte="aaaaa", fusions=[[97, 97]]), [256, 256, 97])

    def test_aller_retour_sur_un_texte_jamais_vu(self):
        fusions = self.demander("fusions", commande="entrainer", texte=FABLES, nombre=60)
        texte = "Où est l'été ? 日本 🦊\n"
        jetons = self.demander("jetons", commande="encoder", texte=texte, fusions=fusions)
        self.assertLess(len(jetons), len(texte.encode()))
        self.assertEqual(bytes(self.demander("octets", commande="decoder", jetons=jetons, fusions=fusions)).decode(), texte)

    # Attention
    def test_attention_calculee_a_la_main(self):
        demande = {"commande": "attention", "q": [[1, 0], [0, 1], [1, 1]], "k": [[1, 0], [0, 1], [1, 1]],
                   "v": [[1, 0], [0, 2], [3, 1]], "masque": True}
        a = math.exp(1 / math.sqrt(2))
        b = math.exp(2 / math.sqrt(2))
        poids = self.demander("poids", **demande)
        self.proches(poids[0], [1, 0, 0])
        self.proches(poids[1], [1 / (1 + a), a / (1 + a), 0])
        self.proches(poids[2], [a / (2 * a + b), a / (2 * a + b), b / (2 * a + b)])
        self.proches(self.demander("sortie", **demande)[1], [1 / (1 + a), 2 * a / (1 + a)])

    def test_le_futur_ne_change_pas_le_passe(self):
        demande = {"commande": "attention", "q": [[1, 0], [0, 1]], "k": [[1, 0], [0, 1]], "v": [[1, 0], [0, 1]]}
        autre = {**demande, "k": [[1, 0], [9, 9]], "v": [[1, 0], [9, 9]]}
        self.assertEqual(self.demander("sortie", **demande, masque=True)[0], self.demander("sortie", **autre, masque=True)[0])
        self.assertNotEqual(self.demander("sortie", **demande, masque=False)[0], self.demander("sortie", **autre, masque=False)[0])

    def test_dimensions_incompatibles(self):
        r = lancer(commande="attention", q=[[1, 0]], k=[[1, 0, 0]], v=[[1]], masque=False)
        self.assertEqual((r.returncode, r.stdout), (1, ""))
        self.assertIn("entrée invalide", r.stderr)

    # Échantillonneur
    def test_temperature(self):
        e = [math.exp(s / 0.5) for s in SCORES]
        self.proches(self.distribution(temperature=0.5), [x / sum(e) for x in e])

    def test_temperature_nulle(self):
        self.assertEqual(self.distribution([1.0, 5.0, 5.0], temperature=0), [0, 1, 0])

    def test_top_k_puis_top_p(self):
        self.proches(self.distribution(top_k=2), [math.e / (1 + math.e), 1 / (1 + math.e), 0, 0, 0])
        p = self.distribution(top_p=0.9)
        self.assertEqual([x > 0 for x in p], [True, True, True, False, False])
        self.assertAlmostEqual(sum(p), 1)
        self.assertEqual(self.distribution(top_p=0.01), [1, 0, 0, 0, 0])     # Il reste toujours un candidat.

    def test_grands_scores(self):
        self.proches(self.distribution([1000.0, 1000.0]), [0.5, 0.5])

    def test_tirage(self):
        p = [0.2, 0.0, 0.5, 0.3]
        for hasard, attendu in ((0, 0), (0.19, 0), (0.2, 2), (0.69, 2), (0.71, 3), (0.999, 3)):
            self.assertEqual(self.demander("jeton", commande="tirer", probabilites=p, hasard=hasard), attendu, hasard)
        self.assertEqual(self.demander("jeton", commande="tirer", probabilites=[0.5, 0.4999, 0], hasard=0.99995), 1)


if __name__ == "__main__":
    unittest.main()
