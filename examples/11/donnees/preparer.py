"""Construit le corpus de recherche : les fragments du chapitre 10, un catalogue de pièces et 60 questions jugées.

python3 preparer.py            écrit corpus.jsonl et questions.jsonl, sans modèle
"""
import json
import pathlib
import subprocess
import sys
import tempfile

ICI = pathlib.Path(__file__).parent
ATELIER = ICI.parent.parent / "10"

GAMMES = [("AX", "Onduleur", "protège un poste ou un petit serveur contre les coupures de courant", ["650 VA", "1 000 VA", "1 500 VA"]),
          ("KB", "Clavier", "clavier silencieux avec pavé numérique, disposition française", ["filaire", "sans fil", "rétroéclairé"]),
          ("SW", "Commutateur réseau", "relie les appareils d'un étage en gigabit", ["8 ports", "24 ports", "48 ports"]),
          ("SD", "Disque SSD", "stockage rapide pour serveur, garanti cinq ans", ["960 Go", "1,92 To", "3,84 To"])]


def catalogue():
    """Des références qui se ressemblent beaucoup : c'est le cas difficile."""
    for lettres, nom, usage, variantes in GAMMES:
        for serie in range(5):
            for i, variante in enumerate(variantes):
                reference = f"{lettres}-{4410 + serie * 110 + i}-{'ABCDE'[serie]}"
                yield {"id": f"piece-{reference.lower()}", "source": "catalogue.csv", "titre": f"Pièces détachées > {nom}",
                       "equipe": "achats", "texte": f"{nom} {variante}, référence {reference}. Ce modèle {usage}. "
                                                   f"Délai de livraison : {2 + (serie * 3 + i) % 7} jours."}


# (type, question, preuves) : un fragment est bon s'il contient toutes les preuves.
SENS = [("Je me suis trompé plusieurs fois de code et je ne peux plus entrer", ["verrouillé", "15 minutes"]),
        ("On m'a dérobé mon ordinateur portable", ["Déclarez le vol"]),
        ("Mon téléphone a disparu, je ne reçois plus les codes", ["poste 4000", "appel vidéo"]),
        ("Quelqu'un m'écrit pour obtenir mes identifiants", ["tentative de fraude"]),
        ("Combien gagne-t-on en plus quand on est de garde ?", ["280 euros"]),
        ("Mes documents sont-ils perdus si mon PC tombe en panne ?", ["copiés chaque heure"]),
        ("Le navigateur dit que le site interne n'est pas sûr", ["navigateur affichera"]),
        ("Pourquoi la boutique a-t-elle été coupée au printemps ?", ["cause directe"]),
        ("Combien d'argent a coûté la panne en ventes manquées ?", ["640 commandes"]),
        ("Annuler une livraison de logiciel qui se passe mal", ["Revenir en arrière"]),
        ("Est-il permis de publier du code juste avant le week-end ?", ["vendredi après 15 h"]),
        ("Que deviennent les mails d'un salarié qui quitte l'entreprise ?", ["90 jours, puis effacés"]),
        ("Travailler depuis chez soi, combien de fois par semaine ?", ["deux jours par semaine"]),
        ("La feuille est coincée dans la machine à imprimer", ["bac", "rouleau"]),
        ("Bloquer un créneau pour se retrouver à plusieurs", ["réservation se fait dans l'agenda"]),
        ("L'application affiche trop de clients déjà connectés", ["contourne PgBouncer"]),
        ("Retrouver les données telles qu'elles étaient hier soir", ["restaurer --base"]),
        ("Où sont rangées les copies de secours hors du site ?", ["Lyon"]),
        ("Couper les notifications pendant une maintenance", ["mise en silence"]),
        ("Un consultant externe doit accéder au réseau", ["prestataire reçoit"])]
REFERENCES = ["AX-4411-A", "SW-4632-C", "KB-4740-D", "SD-4521-B", "AX-4850-E", "SW-4410-A", "KB-4522-B", "SD-4742-D", "AX-4631-C",
              "SW-4851-E", "KB-4410-A", "SD-4630-C", "AX-4520-B", "SW-4741-D", "KB-4852-E", "SD-4412-A", "AX-4742-D", "SW-4521-B",
              "KB-4631-C", "SD-4850-E"]
FORMES = ["{}", "Délai de livraison de {}", "Avez-vous la pièce {} ?", "commande {} urgente"]


def corpus():
    with tempfile.TemporaryDirectory() as sortie:
        subprocess.run([sys.executable, ATELIER / "solution/python3/ingerer.py", "dossier", sortie, ATELIER / "donnees/propres",
                        ATELIER / "donnees/imparfaits"], check=True, capture_output=True)
        fragments = [json.loads(l) for l in (pathlib.Path(sortie) / "fragments.jsonl").read_text("utf-8").splitlines()]
    return [{c: f[c] for c in ("id", "source", "titre", "equipe", "texte")} for f in fragments] + list(catalogue())


def questions(fragments):
    mots = json.loads((ATELIER / "mesures/questions.json").read_text("utf-8"))[:20]
    toutes = [("mots", q, p) for q, p in mots] + [("sens", q, p) for q, p in SENS] \
        + [("reference", FORMES[i % 4].format(r), [r]) for i, r in enumerate(REFERENCES)]
    for genre, question, preuves in toutes:
        bons = [f["id"] for f in fragments if all(p.lower() in " ".join((f["titre"] + "\n" + f["texte"]).split()).lower() for p in preuves)]
        if not bons:
            sys.exit(f"Aucun fragment pour : {question}")
        yield {"genre": genre, "question": question, "bons": bons}


def ecrire(nom, elements):
    (ICI / nom).write_text("".join(json.dumps(e, ensure_ascii=False) + "\n" for e in elements), "utf-8")
    print(nom, len(elements))


if __name__ == "__main__":
    fragments = corpus()
    ecrire("corpus.jsonl", fragments)
    ecrire("questions.jsonl", list(questions(fragments)))
