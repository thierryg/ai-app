"""Incrément 08 : les outils et leur boucle, sans réseau ni vrai modèle."""
import json
import pathlib
import tempfile
import unittest

from assistant import adaptateurs, domaine, outils


def appel(nom, arguments, identifiant="a1"):
    return {"id": identifiant, "type": "function", "function": {"name": nom, "arguments": json.dumps(arguments)}}


class Recitant:
    """Un modèle qui suit un scénario. Il garde les messages reçus."""

    def __init__(self, *tours):
        self.tours, self.recus = list(tours), []

    def echanger(self, messages, contrats):
        self.recus = list(messages)
        etape = self.tours.pop(0) if len(self.tours) > 1 else self.tours[0]
        if isinstance(etape, str):
            return {"role": "assistant", "content": etape}, "stop"
        return {"role": "assistant", "content": None, "tool_calls": etape}, "tool_calls"


class Boucle(unittest.TestCase):
    def setUp(self):
        temporaire = tempfile.TemporaryDirectory()
        self.addCleanup(temporaire.cleanup)
        self.dossier = pathlib.Path(temporaire.name)
        (self.dossier / "web.log").write_text("un\ndeux\ntrois\n")
        (self.dossier / "lien.log").symlink_to("/etc/passwd")
        self.outils = outils.OutilsSysteme(self.dossier, ["web"], ["echo", "actif"])

    def demander(self, *tours):
        self.modele = Recitant(*tours)
        assistant = domaine.Assistant(outils.ModeleAvecOutils(self.modele, self.outils), adaptateurs.DepotMemoire())
        return assistant.demander("cle-0001", "Que se passe-t-il ?")[0].reponse

    def resultat(self, nom, arguments):
        self.demander([appel(nom, arguments)], "fini")
        return json.loads(self.modele.recus[-1]["content"])

    def test_aller_retour(self):
        self.assertEqual(self.demander([appel("lire_journal", {"fichier": "web.log", "lignes": 2})], "Tout va bien."), "Tout va bien.")
        self.assertEqual(json.loads(self.modele.recus[-1]["content"]), {"resultat": "deux\ntrois"})

    def test_outils(self):
        self.assertEqual(self.resultat("lister_journaux", {}), {"resultat": ["web.log"]})
        self.assertEqual(self.resultat("etat_service", {"service": "web"}), {"resultat": "actif web"})

    def test_refus(self):
        for nom, arguments in (("rm", {}), ("lire_journal", {"fichier": "lien.log", "lignes": 5}), ("etat_service", ["web"]),
                               ("lire_journal", {"fichier": "../x.log", "lignes": 5}), ("etat_service", {"service": "web; id"}),
                               ("lire_journal", {"fichier": "web.log", "lignes": True})):
            with self.subTest(arguments):
                self.assertEqual(set(self.resultat(nom, arguments)), {"erreur"})

    def test_boucles_arretees(self):
        with self.assertRaisesRegex(domaine.ModeleIndisponible, "répète"):
            self.demander([appel("lister_journaux", {})])
        tours = [[appel("lire_journal", {"fichier": "web.log", "lignes": n})] for n in range(1, 10)]
        with self.assertRaisesRegex(domaine.ModeleIndisponible, "6 tours"):
            self.demander(*tours)


if __name__ == "__main__":
    unittest.main()
