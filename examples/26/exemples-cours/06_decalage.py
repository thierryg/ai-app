"""Le même modèle, le même disque. Seul le calcul des variables diffère entre l'entraînement et le service."""
import json

import chemins
from parc import parc
from prevoir import NOMS, charger, probabilite, variables

modele = charger(chemins.CHAPITRE / "donnees/modele.json")
disques = {}
for jour, disque, role, capacite, utilise, ecrit in parc(293):
    disques.setdefault((disque, role, capacite), []).append((jour, utilise, ecrit))


def juste(role, capacite, m):
    return variables(role, capacite, m)


def fraction(role, capacite, m):                       # Le nouvel agent envoie 0,83.
    return variables(role, capacite, [(j, u / 100, e) for j, u, e in m])


def octets(role, capacite, m):                         # Go au lieu de Gio pour ce qui est écrit : 7 % d'écart, invisible à l'œil.
    return variables(role, capacite, [(j, u, e * 1.0737) for j, u, e in m])


def six_heures(role, capacite, m):                     # Le service calcule à 6 h : le dernier jour n'a écrit qu'un quart.
    return variables(role, capacite, [*m[:-1], (m[-1][0], m[-1][1] - 0.75 * (m[-1][1] - m[-2][1]), m[-1][2] / 4)])


def role_absent(role, capacite, m):                    # Un champ renommé en amont, remplacé par une valeur « par défaut ».
    return variables("fichiers", capacite, m)


cas = [(role, capacite, m[f - 8:f]) for (_, role, capacite), m in disques.items() for f in range(240, 293, 4)]
reference = [probabilite(modele, juste(*c)) >= modele["seuil"] for c in cas]
print(f"{len(cas)} demandes, {sum(reference)} alertes quand le calcul est juste\n")
print(f"{'':14}{'alertes':>8}{'perdues':>9}{'en trop':>9}")
for f in (fraction, octets, six_heures, role_absent):
    a = [probabilite(modele, f(*c)) >= modele["seuil"] for c in cas]
    print(f"{f.__name__:14}{sum(a):8}{sum(r and not v for r, v in zip(reference, a)):9}{sum(v and not r for r, v in zip(reference, a)):9}")

role, capacite, m = cas[reference.index(True)]
print("\nchercher la variable fautive, sur UNE demande :")
for nom, a, b in zip(NOMS, juste(role, capacite, m), six_heures(role, capacite, m)):
    if abs(a - b) > 1e-9:
        print(f"   {nom:11} entraînement {a:8.3f}   service {b:8.3f}")
print(json.dumps({"proba juste": round(probabilite(modele, juste(role, capacite, m)), 3), "proba servie": round(probabilite(modele, six_heures(role, capacite, m)), 3)}))
