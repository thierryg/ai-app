"""Mini-lab 1, corrigé."""
import re

PASSAGES = ["Après cinq essais ratés, le compte est verrouillé pendant 15 minutes. Il se déverrouille seul.",
            "Les services internes utilisent notre propre autorité. Ses certificats durent **90 jours**."]


def lisse(texte):
    return re.sub(r"[\s*`]+", " ", texte.casefold()).strip()


def verifier(citations, passages):
    decisions = []
    for c in citations:
        extrait = lisse(c["extrait"])
        presents = [n for n, p in enumerate(passages, 1) if extrait and extrait in lisse(p)]
        decisions.append("vraie" if c["passage"] in presents else "mauvais passage" if presents else "absente")
    return decisions


if __name__ == "__main__":
    essais = [(1, "verrouillé pendant 15 minutes"), (2, "certificats durent 90 jours"), (1, "certificats durent 90 jours"),
              (1, "verrouillé pendant 30 minutes"), (1, "le compte se débloque après un quart d'heure"), (1, "Il se déverrouille seul")]
    for (n, extrait), decision in zip(essais, verifier([{"passage": n, "extrait": e} for n, e in essais], PASSAGES)):
        print(f"{decision:<16} [{n}] {extrait}")
