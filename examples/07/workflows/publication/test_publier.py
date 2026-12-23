"""Le workflow entier, avec un faux modèle qui récite plus ou moins bien les réponses attendues."""
import json
import pathlib
import tempfile
import unittest
from unittest import mock

import publier

REPONSES = {c["entree"]: c["attendu"] for jeu in ("mise-au-point", "test")
            for c in publier.banc.lire_jsonl(publier.DONNEES / f"{jeu}.jsonl")}


def faux_modele(messages, maximum=16):
    """La consigne contient « niveau N » : le modèle répond juste pour N entrées sur 10 environ."""
    niveau = int(messages[0]["content"].split("niveau ")[1].split()[0])
    entree = messages[-1]["content"].removeprefix("<message>\n").removesuffix("\n</message>")
    rang = list(REPONSES).index(entree)
    return (REPONSES[entree] if rang % 10 < niveau else "?"), 10


class Publication(unittest.TestCase):
    def setUp(self):
        temporaire = tempfile.TemporaryDirectory()
        self.addCleanup(temporaire.cleanup)
        self.racine = pathlib.Path(temporaire.name)
        self.registre = publier.Registre(self.racine / "registre")
        faux = mock.patch.object(publier.banc, "appeler", side_effect=faux_modele)
        self.appels = faux.start()
        self.addCleanup(faux.stop)

    def version(self, niveau, exemples=()):
        dossier = self.racine / f"v{niveau}-{len(exemples)}"
        dossier.mkdir(exist_ok=True)
        (dossier / "consigne.md").write_text(f"Classe parmi {{{{etiquettes}}}}, niveau {niveau} .")
        (dossier / "etiquettes.txt").write_text("acces reseau materiel logiciel securite")
        if exemples:
            (dossier / "exemples.jsonl").write_text("".join(json.dumps(e) + "\n" for e in exemples))
        return dossier

    def journal(self):
        return [json.loads(x) for x in (self.registre.dossier / "journal.jsonl").read_text().splitlines()]

    def test_premiere_publication(self):
        version, rapport, _ = publier.publier(self.registre, self.version(5))
        self.assertEqual((self.registre.production()["version"], rapport["reussis"]), (version, 15))

    def test_progres_prouve(self):
        publier.publier(self.registre, self.version(4))
        version, _, final = publier.publier(self.registre, self.version(8))
        self.assertEqual((self.registre.production()["version"], final["reussis"]), (version, 24))

    def test_regression_bloquee(self):
        version, _, _ = publier.publier(self.registre, self.version(8))
        with self.assertRaisesRegex(publier.Arret, "régression"):
            publier.publier(self.registre, self.version(7))
        self.assertEqual(self.registre.production()["version"], version)
        self.assertEqual(self.journal()[-1]["evenement"], "refus")

    def test_indecis_exige_une_raison(self):
        publier.publier(self.registre, self.version(6))
        with self.assertRaisesRegex(publier.Arret, "non prouvé"):
            publier.publier(self.registre, self.version(7))
        publier.publier(self.registre, self.version(7), "demande du support")
        self.assertEqual(self.journal()[-1]["approbation"], "demande du support")

    def test_le_test_ne_sert_pas_a_choisir(self):
        publier.publier(self.registre, self.version(8))
        self.appels.reset_mock()
        with self.assertRaises(publier.Arret):
            publier.publier(self.registre, self.version(7))
        self.assertEqual(self.appels.call_count, 30)    # Le jeu de test n'a pas été ouvert.

    def test_fuite_arretee_avant_tout_appel(self):
        fuite = [{"entree": "MA souris sans fil perd la connexion toutes les cinq minutes", "attendu": "materiel"}]
        with self.assertRaisesRegex(publier.Arret, "m18"):
            publier.publier(self.registre, self.version(9, fuite))
        self.appels.assert_not_called()

    def test_retour(self):
        premiere, _, _ = publier.publier(self.registre, self.version(4))
        publier.publier(self.registre, self.version(9))
        self.appels.reset_mock()
        self.assertEqual(publier.retour(self.registre), premiere)
        self.appels.assert_not_called()
        self.assertEqual(self.registre.production()["version"], premiere)
        with self.assertRaises(publier.Arret):
            publier.retour(self.registre)
        publier.publier(self.registre, self.version(8))     # La référence est mesurée de nouveau.

    def test_copie_modifiee(self):
        premiere, _, _ = publier.publier(self.registre, self.version(4))
        publier.publier(self.registre, self.version(9))
        (self.registre.dossier / "versions" / premiere / "consigne.md").write_text("autre {{etiquettes}}")
        with self.assertRaisesRegex(publier.Arret, "modifiée"):
            publier.retour(self.registre)


if __name__ == "__main__":
    unittest.main()
