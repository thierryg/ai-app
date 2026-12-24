"""Trois façons de découper la même page."""
import pathlib
import re

PAGE = pathlib.Path(__file__).parent.parent / "donnees/propres/surveillance.md"


def taille_fixe(texte, taille=40, recouvrement=0):
    mots = texte.split()
    pas = taille - recouvrement
    return [" ".join(mots[i:i + taille]) for i in range(0, max(1, len(mots) - recouvrement), pas)]


def par_titre(texte):
    """Chaque section devient un fragment, précédé du chemin de ses titres."""
    chemin, fragments, corps = {}, [], []

    def fermer():
        if any(ligne.strip() for ligne in corps):
            fragments.append(" > ".join(chemin.values()) + "\n" + "\n".join(corps).strip())
        corps.clear()

    for ligne in texte.split("\n"):
        if titre := re.match(r"(#+) (.+)", ligne):
            fermer()
            niveau = len(titre[1])
            chemin = {n: t for n, t in chemin.items() if n < niveau} | {niveau: titre[2]}
        else:
            corps.append(ligne)
    fermer()
    return fragments


if __name__ == "__main__":
    texte = PAGE.read_text("utf-8").split("---\n", 2)[2]
    for nom, fragments in (("40 mots", taille_fixe(texte)), ("40 mots, 10 en commun", taille_fixe(texte, 40, 10)),
                           ("par titre", par_titre(texte))):
        trouve = next(f for f in fragments if "P1" in f)
        print(f"=== {nom} : {len(fragments)} fragments. Celui qui contient P1 :\n{trouve}\n")
