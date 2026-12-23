"""Router vers le bon traitement. Même modèle, deux traitements : réponse directe, ou étape par étape.

Le second écrit beaucoup plus de jetons : il joue le rôle du modèle cher. Les réponses sont calculées par le programme.
"""
import concurrent.futures
import random
import re

from commun import appeler

DIRECTE = ("Réponds par le nombre seul, sans rien ajouter.", 16)
ETAPES = ("Résous étape par étape, en une courte ligne par calcul. "
          "Termine par une ligne « Réponse : » suivie du nombre.", 400)


def problemes(graine=9):
    hasard = random.Random(graine)
    for _ in range(30):
        a, b = hasard.randint(11, 60), hasard.randint(3, 40)
        yield f"Une salle contient {a} serveurs. {b} serveurs arrivent. Combien de serveurs y a-t-il maintenant ?", a + b
    for _ in range(30):
        baies, serveurs, pannes, ajout = (hasard.randint(3, 9), hasard.randint(6, 14), hasard.randint(2, 9), hasard.randint(11, 29))
        yield (f"Une salle contient {baies} baies de {serveurs} serveurs. {pannes} serveurs sont retirés, puis la moitié "
               f"des {ajout * 2} serveurs commandés arrive. Combien de serveurs y a-t-il maintenant ?", baies * serveurs - pannes + ajout)


def resoudre(texte, traitement, **options):
    consigne, maximum = traitement
    reponse, usage = appeler([{"role": "system", "content": consigne}, {"role": "user", "content": texte}], max_tokens=maximum, **options)
    nombres = re.findall(r"\d+", reponse.rpartition("Réponse")[2])
    return int(nombres[-1]) if nombres else None, usage["completion_tokens"]


def direct(texte):
    return resoudre(texte, DIRECTE)


def etapes(texte):
    return resoudre(texte, ETAPES)


def regle(texte):
    """Plus de deux nombres : difficile. Lisible, gratuite, et propre à ces questions."""
    return (etapes if len(re.findall(r"\d+", texte)) > 2 else direct)(texte)


def cascade(texte):
    """Trois essais bon marché avec du hasard. S'ils s'accordent, on garde. Sinon, on paie le traitement cher."""
    essais = [resoudre(texte, DIRECTE, temperature=0.8, seed=graine) for graine in (1, 2, 3)]
    depense = sum(jetons for _, jetons in essais)
    if len({valeur for valeur, _ in essais}) == 1:
        return essais[0][0], depense
    valeur, jetons = etapes(texte)
    return valeur, depense + jetons


if __name__ == "__main__":
    cas = list(problemes())
    print("stratégie   faciles  difficiles  jetons écrits : faciles, difficiles")
    for strategie in (direct, etapes, regle, cascade):
        with concurrent.futures.ThreadPoolExecutor(8) as groupe:
            r = list(groupe.map(lambda c: strategie(c[0]), cas))
        justes = [valeur == attendu for (valeur, _), (_, attendu) in zip(r, cas)]
        print(f"{strategie.__name__:10} {sum(justes[:30]):4}/30  {sum(justes[30:]):7}/30  {sum(j for _, j in r[:30]):14}  {sum(j for _, j in r[30:]):10}")
