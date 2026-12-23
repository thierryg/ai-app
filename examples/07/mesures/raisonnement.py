"""Réponse directe ou étape par étape ? Vingt petits problèmes dont la réponse est calculée par le programme.

    LLM_BASE_URL=http://127.0.0.1:11700/v1 LLM_MODEL=q8_0 python3 raisonnement.py
"""
import concurrent.futures
import random
import re

from techniques import banc


def problemes(nombre=20, graine=5):
    hasard = random.Random(graine)
    for _ in range(nombre):
        baies, serveurs, pannes, ajout = (hasard.randint(3, 9), hasard.randint(6, 14), hasard.randint(2, 9),
                                          hasard.randint(11, 29))
        yield (f"Une salle contient {baies} baies de {serveurs} serveurs. {pannes} serveurs sont retirés, puis la moitié "
               f"des {ajout * 2} serveurs commandés arrive. Combien de serveurs y a-t-il maintenant ?",
               baies * serveurs - pannes + ajout)


CONSIGNES = {
    "directe": ("Réponds par le nombre seul, sans rien ajouter.", 16),
    "étape par étape": ("Résous étape par étape, en une courte ligne par calcul. "
                        "Termine par une ligne « Réponse : » suivie du nombre.", 400),
}

if __name__ == "__main__":
    cas = list(problemes())
    for nom, (consigne, maximum) in CONSIGNES.items():
        def un(probleme):
            texte, jetons = banc.appeler([{"role": "system", "content": consigne},
                                          {"role": "user", "content": probleme[0]}], maximum)
            nombres = re.findall(r"\d+", texte.rpartition("Réponse")[2])
            return bool(nombres) and int(nombres[-1]) == probleme[1], jetons, texte
        with concurrent.futures.ThreadPoolExecutor(4) as groupe:
            r = list(groupe.map(un, cas))
        print(f"{nom:16} {sum(x[0] for x in r):2}/20   {sum(x[1] for x in r) / 20:4.0f} jetons par problème")
        print("   exemple :", r[0][2].replace("\n", " | ")[:300], "  attendu", cas[0][1])
