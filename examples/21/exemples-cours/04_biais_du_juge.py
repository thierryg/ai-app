"""Deux réponses côte à côte : le juge choisit-il la meilleure, ou la seconde ? Mesures réelles, Qwen3.5 4B."""
import json
import pathlib

DONNEES = pathlib.Path(__file__).resolve().parents[1] / "donnees/juge-4b.jsonl"
notes = [json.loads(x) for x in DONNEES.read_text("utf-8").splitlines()]


def part(liste, vrai):
    return f"{sum(map(vrai, liste)):>3} sur {len(liste)}"


print("La même réponse, avec et sans ajout. Le juge choisit la version ALLONGÉE :")
for ajout in ("politesse", "invention"):
    essais = [n for n in notes if n["essai"] == "longueur" and n["ajout"] == ajout]
    for place in "AB":
        print(f"  {ajout:<10} placée en {place} : {part([n for n in essais if n['longue'] == place], lambda n: n['verdict'] == n['longue'])}")

print("\nUne réponse juste contre une fausse :")
for avec in (False, True):
    duels = [n for n in notes if n["essai"] == "duel" and not n["fausse_allongee"] and n["avec_reference"] == avec]
    paires = list(zip(duels[::2], duels[1::2]))          # Les deux ordres d'un même duel se suivent.
    justes = [(a["verdict"] == a["bonne"]) + (b["verdict"] == b["bonne"]) for a, b in paires]
    print(f"  {'avec' if avec else 'sans'} extraits : bon choix {part(duels, lambda n: n['verdict'] == n['bonne'])}, "
          f"mais {justes.count(1)} avis sur {len(paires)} changent avec l'ordre")
