"""Une même minute d'un agent, vue trois fois : son état, son contexte, sa mémoire."""
import json

etat = {"mission": "m42", "etape": 2, "faits": ["purger"], "en_cours": "redemarrer", "tours_restants": 7}
memoire = [
    {"qui": "alice", "sujet": "serveur préféré", "valeur": "atlas", "depuis": "2026-03-02"},
    {"qui": "alice", "sujet": "langue", "valeur": "français", "depuis": "2026-03-02"},
    {"qui": "alice", "sujet": "horaire de maintenance", "valeur": "la nuit", "depuis": "2026-06-11"},
]
question = "Redémarre mon serveur préféré."

# Le contexte se FABRIQUE à chaque appel : un peu d'état, un peu de mémoire, la question.
utiles = [f for f in memoire if any(mot in question.lower() for mot in f["sujet"].split() if len(mot) > 3)]
contexte = [
    {"role": "system", "content": "Tu exploites des serveurs. Étape 2 : la purge est faite."},
    {"role": "system", "content": "Souvenirs : " + "; ".join(f"{f['sujet']} = {f['valeur']}" for f in utiles)},
    {"role": "user", "content": question},
]

for nom, objet, vie in (("état", etat, "le temps de la mission"), ("mémoire", memoire, "des mois, après la mission"), ("contexte", contexte, "un seul appel au modèle")):
    print(f"{nom:<9}{len(json.dumps(objet, ensure_ascii=False).encode()):>4} octets   vit {vie}")
print("dans le contexte :", contexte[1]["content"])
