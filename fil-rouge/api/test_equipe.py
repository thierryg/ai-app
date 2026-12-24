"""Incrément 17 : deux agents spécialisés, sans réseau ni vrai modèle."""
import json
import pathlib
import tempfile
import unittest

from assistant import documents, domaine, equipe, outils
from test_agent import CHERCHER, Documents, fin
from test_outils import appel

LIRE = [appel("lire_journal", {"fichier": "web.log", "lignes": 5})]


class Modele:
    """Répond selon les outils proposés : c'est ce qui distingue les deux agents."""

    def __init__(self, documentaliste, systeme):
        self.roles, self.vus = {"chercher_documents": iter(documentaliste), "lire_journal": iter(systeme)}, {}

    def echanger(self, messages, contrats):
        noms = {c["function"]["name"] for c in contrats}
        role = next(r for r in self.roles if r in noms)
        self.vus[role] = (noms, json.dumps(messages, ensure_ascii=False))
        tour = next(self.roles[role])
        if isinstance(tour, Exception):
            raise tour
        return {"role": "assistant", "content": None, "tool_calls": tour}, "tool_calls"


class EquipeSpecialisee(unittest.TestCase):
    def demander(self, documentaliste, systeme):
        d = tempfile.TemporaryDirectory()
        self.addCleanup(d.cleanup)
        (pathlib.Path(d.name) / "web.log").write_text("démarrage\ndisque plein sur /var\n")
        self.modele, self.journal = Modele(documentaliste, systeme), []
        return equipe.Equipe(self.modele, outils.OutilsSysteme(d.name, ["web"], ["echo", "failed"]), Documents(), journal=self.journal.append).completer("Et la panne ?")

    def test_deux_reponses_cote_a_cote(self):
        r = self.demander([CHERCHER, fin()], [LIRE, fin(reponse="Le disque est plein.", preuves=["disque plein sur /var"])])
        self.assertTrue(r.startswith("Documents : 15 minutes.") and "Système : Le disque est plein." in r, r)
        self.assertEqual({ligne["agent"] for ligne in self.journal}, {"Documents", "Système"})

    def test_chacun_ses_outils_et_son_contexte(self):
        self.demander([CHERCHER, fin()], [LIRE, fin("absent", "", [])])
        (noms, vu), (noms_systeme, vu_systeme) = self.modele.vus["chercher_documents"], self.modele.vus["lire_journal"]
        self.assertEqual(noms, {"chercher_documents", "terminer"})
        self.assertNotIn("chercher_documents", noms_systeme)
        self.assertNotIn("disque plein", vu)
        self.assertNotIn("priorité 1 se traite", vu_systeme)

    def test_une_panne_se_dit(self):
        r = self.demander([domaine.ModeleIndisponible("coupé")], [LIRE, fin(reponse="Plein.", preuves=["disque plein sur /var"])])
        self.assertTrue(r.startswith("Système : Plein.") and "« Documents » n'a pas pu conclure" in r, r)
        with self.assertRaises(domaine.ModeleIndisponible):
            self.demander([domaine.ModeleIndisponible("coupé")], [domaine.ModeleIndisponible("coupé")])

    def test_personne_ne_sait(self):
        absent = fin("absent", "", [])
        self.assertEqual(self.demander([CHERCHER, absent], [LIRE, absent]), documents.ABSENT)


if __name__ == "__main__":
    unittest.main()
