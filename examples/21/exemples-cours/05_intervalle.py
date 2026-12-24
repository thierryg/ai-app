"""43 bonnes réponses hier, 47 aujourd'hui. Est-ce un progrès ? Réponses réelles du chapitre 12, étapes 1 et 3."""
import math
import pathlib
import sys

ICI = pathlib.Path(__file__).resolve()
sys.path.insert(0, str(ICI.parents[1] / "solution/python3"))
import barriere  # noqa: E402

DONNEES = ICI.parents[1] / "donnees"
cas = barriere.lire_jsonl(DONNEES / "documents.jsonl")
rendus = {(e["version"], e["question"]): e["rendu"] for e in barriere.lire_jsonl(DONNEES / "enregistrements.jsonl")}
v1, v2 = ([int(barriere.premier_echec(c, rendus[v, c["question"]], None) is None) for c in cas] for v in ("v1", "v2"))
n = len(cas)


def erreur_type(valeurs):
    moyenne = sum(valeurs) / len(valeurs)
    return math.sqrt(sum((x - moyenne) ** 2 for x in valeurs)) / len(valeurs)


def afficher(nom, ecart, erreur):
    print(f"{nom:<28}{ecart:+.1%}   de {ecart - 1.96 * erreur:+.1%} à {ecart + 1.96 * erreur:+.1%}")


print(f"v1 : {sum(v1)}/{n}   v2 : {sum(v2)}/{n}   gagnés : {sum(b > a for a, b in zip(v1, v2))}   perdus : {sum(b < a for a, b in zip(v1, v2))}\n")
ecarts = [b - a for a, b in zip(v1, v2)]
afficher("comme deux jeux séparés", sum(ecarts) / n, math.hypot(erreur_type(v1), erreur_type(v2)))
afficher("cas par cas (apparié)", sum(ecarts) / n, erreur_type(ecarts))
