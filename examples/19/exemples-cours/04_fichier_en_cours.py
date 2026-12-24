"""Un dossier surveillé : le fichier apparaît avant d'être complet."""
import pathlib
import tempfile

FACTURE = "FACTURE\nFournisseur : Morel\nMontant : 4 200,00 €\n"


def lire_montant(fichier):
    ligne = [mot for mot in fichier.read_text("utf-8").splitlines() if mot.startswith("Montant")]
    return ligne[0].removeprefix("Montant : ") if ligne else "aucun montant"


def deposer(dossier, propre):
    """Écrit la facture en deux fois, comme une copie lente. Rend ce que le déclencheur voit entre les deux."""
    fichier = dossier / "facture.txt"
    cible = dossier / "facture.txt.part" if propre else fichier
    with open(cible, "w", encoding="utf-8") as f:
        f.write(FACTURE[:42])
        f.flush()
        vu = [lire_montant(x) for x in dossier.glob("*.txt")]    # Le déclencheur passe maintenant.
        f.write(FACTURE[42:])
    if propre:
        cible.rename(fichier)                                    # Sur un même disque, le nom apparaît d'un seul coup.
    return vu, [lire_montant(x) for x in dossier.glob("*.txt")]


if __name__ == "__main__":
    for propre in (False, True):
        with tempfile.TemporaryDirectory() as d:
            pendant, apres = deposer(pathlib.Path(d), propre)
        print("nom provisoire" if propre else "écriture directe", "| pendant la copie :", pendant or "rien à lire", "| ensuite :", apres)
