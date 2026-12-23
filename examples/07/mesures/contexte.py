"""Deux effets d'un contexte long : le bruit qui gêne une tâche, et la place d'une information.

    LLM_BASE_URL=http://127.0.0.1:11700/v1 LLM_MODEL=q8_0 python3 contexte.py
"""
import concurrent.futures
import random
import sys

import banc_commun as commun
from techniques import ETIQUETTES, EXEMPLES, REGLES, banc

SUJETS = ("Le restaurant d'entreprise", "Le parking souterrain", "La salle de sport", "Le comité des fêtes",
          "La navette du matin", "La bibliothèque", "Le jardin partagé", "La crèche", "L'accueil", "Le service courrier")
FAITS = ("ouvre à {h} heures et ferme à {f} heures", "accepte au plus {n} personnes à la fois",
         "sera fermé {n} jours au mois d'août", "demande une inscription {h} jours à l'avance",
         "a changé de responsable il y a {h} mois")


def remplissage(phrases, hasard):
    return " ".join(f"{hasard.choice(SUJETS)} {hasard.choice(FAITS)}."
                    .format(h=hasard.randint(6, 11), f=hasard.randint(14, 20), n=hasard.randint(12, 90))
                    for _ in range(phrases))


def bruit():
    """La même tâche de tri, avec de plus en plus de texte vrai mais inutile dans la consigne."""
    print("phrases inutiles   jetons par cas   mise au point   test")
    cas = [commun.cas("mise-au-point"), commun.cas("test")]
    for phrases in (0, 20, 60, 120, 240):
        consigne = REGLES + ("\n\nInformations générales sur l'entreprise :\n" + remplissage(phrases, random.Random(1))
                             if phrases else "")
        r = [banc.evaluer(banc.Prompt(consigne, ETIQUETTES, EXEMPLES), c) for c in cas]
        print(f"{phrases:16} {(r[0]['jetons'] + r[1]['jetons']) / 60:16.0f} {r[0]['reussis']:12}/30 {r[1]['reussis']:3}/30",
              flush=True)


def poser(document, questions):
    """Nombre de réponses justes, et jetons d'un appel. « questions » : couples (serveur, code attendu)."""
    def une(paire):
        serveur, code = paire
        texte, jetons = banc.appeler([
            {"role": "system", "content": "Réponds par le code seul, sans rien ajouter."},
            {"role": "user", "content": f"{document}\n\nQuel est le code actuel de {serveur} ?"}])
        return str(code) in texte, jetons
    with concurrent.futures.ThreadPoolExecutor(4) as groupe:
        resultats = list(groupe.map(une, questions))
    return sum(juste for juste, _ in resultats), resultats[0][1]


def position():
    """Une ligne à retrouver parmi N lignes semblables, selon sa place."""
    print("\nlignes  jetons   début  milieu     fin")
    for lignes in (30, 120, 300):
        hasard = random.Random(lignes)
        paires = [(f"srv-{n}", c) for n, c in zip(hasard.sample(range(100, 999), lignes),
                                                  hasard.sample(range(1000, 9999), lignes))]
        document = "\n".join(f"Le code de {serveur} est {code}." for serveur, code in paires)
        milieu = lignes // 2
        scores = [poser(document, choix) for choix in (paires[:10], paires[milieu - 5:milieu + 5], paires[-10:])]
        print(f"{lignes:6} {scores[0][1]:7} " + " ".join(f"{juste:4}/10" for juste, _ in scores), flush=True)


def perime():
    """Un journal où les codes changent : seule la dernière valeur compte. Puis le même savoir, résumé par du code."""
    print("\nlignes   jetons   journal entier   |  jetons   dernières valeurs seulement")
    for lignes in (10, 20, 40, 80, 120, 240):
        justes = [0, 0]
        for graine in (1, 2, 3):
            hasard = random.Random(graine * 1000 + lignes)
            serveurs = [f"srv-{n}" for n in hasard.sample(range(100, 999), 10)]
            journal, actuel = [], {}
            for jour, code in enumerate(hasard.sample(range(1000, 9999), lignes), 1):
                serveur = serveurs[jour % 10]
                actuel[serveur] = code
                journal.append(f"Jour {jour} : le code de {serveur} devient {code}.")
            resume = "\n".join(f"Le code de {s} est {c}." for s, c in actuel.items())
            r = [poser(document, list(actuel.items())) for document in ("\n".join(journal), resume)]
            justes = [ancien + nouveau for ancien, (nouveau, _) in zip(justes, r)]
        print(f"{lignes:6} {r[0][1]:8} {justes[0]:11}/30     | {r[1][1]:7} {justes[1]:11}/30", flush=True)


if __name__ == "__main__":
    for nom in sys.argv[1:] or ("bruit", "position", "perime"):
        {"bruit": bruit, "position": position, "perime": perime}[nom]()
