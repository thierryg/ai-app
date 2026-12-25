"""Une exigence se refuse si personne ne peut dire comment la vérifier. Repérer les mots vagues, et l'absence de nombre."""
import re

VAGUES = ("rapide", "simple", "moderne", "robuste", "sécurisé", "intuitif", "intelligent", "performant", "de qualité", "optimal")
EXIGENCES = ["Le système doit être rapide et robuste.",
             "95 % des réponses arrivent en moins de 4 secondes, avec 10 personnes à la fois.",
             "L'assistant est sécurisé.",
             "Aucune commande n'est exécutée sans l'accord d'une personne : test A7.",
             "Sur 50 questions relues, au moins 45 réponses citent la bonne source."]


def reproches(texte):
    r = [f"« {m} » : à partir de combien ?" for m in VAGUES if m in texte.lower()]
    if not re.search(r"\d|aucun|jamais|toujours", texte.lower()):
        r.append("ni nombre, ni « jamais »")
    return r


if __name__ == "__main__":
    for e in EXIGENCES:
        r = reproches(e)
        print(("refusée  " if r else "acceptée ") + e)
        for x in r:
            print(f"{'':9}- {x}")
