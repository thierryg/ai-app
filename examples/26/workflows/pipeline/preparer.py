"""2. Préparer. Variables, étiquettes, puis une coupe DANS LE TEMPS, avec un trou."""
from commun import NOMS, PARAMETRES, SORTIES, ecrire_csv, exemples, lire_csv

p = PARAMETRES["decoupe"]
tout = sorted(exemples(lire_csv(SORTIES / "mesures.csv")))
fin = tout[-1][0] + 1
debut_test = fin - p["test"]
entrainement = [x for x in tout if x[0] < debut_test - p["ecart"]]
test = [x for x in tout if x[0] >= debut_test]
for nom, lignes in (("entrainement", entrainement), ("test", test)):
    ecrire_csv(SORTIES / f"{nom}.csv", ("jour", "disque", "role", *NOMS, "sature"), lignes)
    print(f"{nom:13} jours {lignes[0][0]:3} à {lignes[-1][0]:3}, {len(lignes)} exemples, {sum(x[-1] for x in lignes) / len(lignes):.1%} saturent")
