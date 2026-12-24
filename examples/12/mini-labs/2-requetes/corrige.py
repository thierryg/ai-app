"""Mini-lab 2, corrigé."""
import json

CONSIGNE = """Tu prépares des recherches dans une documentation. Tu ne réponds jamais à la question.
Écris une à trois questions courtes, compréhensibles sans la conversation : remplace « et », « il », « ça » par ce dont on parle.
Fais une recherche par information demandée. Garde les références et les dates telles quelles."""


def preparer(question, historique, modele):
    texte = "".join(f"Avant : {q}\n" for q in historique) + f"Question : {question}"
    try:
        proposees = json.loads(modele(CONSIGNE, texte))["recherches"]
        recherches = list(dict.fromkeys(r.strip() for r in proposees if isinstance(r, str) and r.strip()))
    except (ValueError, KeyError, TypeError):
        recherches = []
    return recherches[:3] or [question]          # Une réécriture ratée ne doit jamais empêcher de chercher.


def tour_de_role(listes, limite):
    retenus = {}
    for rang in range(max(map(len, listes), default=0)):
        for liste in listes:
            if rang < len(liste):
                retenus.setdefault(liste[rang], None)
    return list(retenus)[:limite]


if __name__ == "__main__":
    postes, telephone = ["vol", "panne", "postes", "commander"], ["téléphone perdu", "vol", "départ", "règles"]
    print("à la suite     ", list(dict.fromkeys(postes + telephone))[:4])
    print("à tour de rôle ", tour_de_role([postes, telephone], 4))
