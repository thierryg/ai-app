"""1. Collecter. Dans une vraie entreprise : une requête à Prometheus ou à l'entrepôt. Ici : le parc simulé."""
import sys

from commun import PARAMETRES, SORTIES, ecrire_csv
from parc import COLONNES, parc

p = PARAMETRES["donnees"]
lignes = [x for x in parc(p["fin"], p["disques"], p["graine"], p["monde"], p["bascule"]) if x[0] >= p["debut"]]
# Le contrat des données : mieux vaut ne pas entraîner que d'entraîner sur du sable.
fautes = [x for x in lignes if not 0 <= x[4] <= 100 or x[5] < 0]
fractions = {x[1] for x in lignes if x[4] <= 1}
if len({(x[0], x[1]) for x in lignes}) != len(lignes) or fautes or len(fractions) > 0.02 * p["disques"]:
    sys.exit(f"données refusées : {len(fautes)} valeur(s) impossible(s), {len(fractions)} disque(s) sous 1 % (fraction au lieu de pourcentage ?)")
ecrire_csv(SORTIES / "mesures.csv", COLONNES, lignes)
print(f"{len(lignes)} mesures, {p['disques']} disques, jours {p['debut']} à {p['fin'] - 1}")
