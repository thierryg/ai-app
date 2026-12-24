"""Incrément 12 : la réponse vient des documents, ou ne vient pas."""
import unittest

from assistant import documents, domaine

VERROU = {"id": "a", "titre": "Comptes > Verrouillé", "texte": "Le compte est **verrouillé** pendant 15 minutes."}
PRIORITE = {"id": "b", "titre": "Alertes > Priorités", "texte": "| P1 | boutique inaccessible | 15 minutes |"}


def reponse(verdict="complet", extrait="verrouillé pendant 15 minutes", suite=""):
    return {"citations": [{"passage": 1, "extrait": extrait}], "reponse": "15 minutes.", "verdict": verdict, "autre_recherche": suite}


class Recitant:
    def __init__(self, *reponses):
        self.reponses, self.messages = list(reponses), []

    def structurer(self, messages, schema):
        self.messages.append(messages)
        return self.reponses.pop(0)


class Etagere:
    def __init__(self):
        self.questions = []

    def chercher(self, question):
        self.questions.append(question)
        return [VERROU] if len(self.questions) == 1 else [VERROU, PRIORITE]


class Documents(unittest.TestCase):
    def demander(self, *reponses):
        self.modele, self.etagere = Recitant(*reponses), Etagere()
        return documents.ModeleAvecDocuments(self.modele, self.etagere).completer("Combien de temps ?")

    def test_reponse_et_source(self):
        self.assertEqual(self.demander(reponse()), "15 minutes.\n\nSources :\n- Comptes > Verrouillé : « verrouillé pendant 15 minutes »")
        self.assertEqual(self.etagere.questions, ["Combien de temps ?"])

    def test_extrait_invente(self):
        self.assertEqual(self.demander(reponse(extrait="verrouillé pendant 30 minutes")), documents.ABSENT)

    def test_une_seule_correction(self):
        texte = self.demander(reponse("partiel", suite="délai d'une P1"), reponse("partiel", "P1 | boutique inaccessible", "encore"))
        self.assertEqual(self.etagere.questions, ["Combien de temps ?", "délai d'une P1"])
        self.assertIn("à vérifier", texte)
        self.assertIn("Alertes > Priorités", texte)
        self.assertEqual(self.modele.messages[1][1]["content"].count(VERROU["texte"]), 1)       # Pas de doublon.

    def test_absent(self):
        self.assertEqual(self.demander(reponse("absent")), documents.ABSENT)

    def test_recherche_en_panne(self):
        with self.assertRaises(domaine.ModeleIndisponible):
            documents.Recherche("http://127.0.0.1:9", "jeton", 1).chercher("q")


if __name__ == "__main__":
    unittest.main()
