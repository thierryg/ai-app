"""Le gagnant change-t-il si l'on modifie un peu les poids ?"""
import importlib.util
import pathlib

chemin = pathlib.Path(__file__).with_name("05_grille.py")
spec = importlib.util.spec_from_file_location("grille", chemin)
grille = importlib.util.module_from_spec(spec)
spec.loader.exec_module(grille)


def sensibilite(candidats, poids, ecart=2):
    """Pour chaque critère, le gagnant quand son poids varie de -ecart à +ecart."""
    resultat = {}
    for critere in poids:
        gagnants = []
        for delta in range(-ecart, ecart + 1):
            essai = {**poids, critere: max(0, poids[critere] + delta)}
            gagnants.append(grille.classer(candidats, essai)[0][0])
        resultat[critere] = gagnants
    return resultat


if __name__ == "__main__":
    print(f"{'variation du poids':<20}-2 -1  0 +1 +2")
    for critere, gagnants in sensibilite(grille.CANDIDATS, grille.POIDS).items():
        verdict = "stable" if len(set(gagnants)) == 1 else "FRAGILE"
        print(f"{critere:<20} {'  '.join(gagnants)}   {verdict}")
