"""Deux agents modifient la même fiche. Sans précaution, le second efface le travail du premier, et personne ne le voit."""


class Fiche:
    def __init__(self):
        self.texte, self.version = "Panne du 12.", 1

    def lire(self):
        return self.texte, self.version

    def ecrire(self, texte, version=None):
        """Avec « version », l'écriture échoue si la fiche a changé depuis la lecture."""
        if version is not None and version != self.version:
            return False
        self.texte, self.version = texte, self.version + 1
        return True


def travailler(prudent):
    fiche = Fiche()
    lus = {agent: fiche.lire() for agent in ("lecteur", "rédacteur")}               # Tous deux lisent la même version.
    ajouts = {"lecteur": " Cause : disque plein.", "rédacteur": " Clients prévenus."}
    for agent, (texte, version) in lus.items():
        if not fiche.ecrire(texte + ajouts[agent], version if prudent else None):
            print(f"    {agent} : la fiche a changé, je relis et je recommence")
            texte, version = fiche.lire()
            fiche.ecrire(texte + ajouts[agent], version)
    return fiche.texte


for prudent in (False, True):
    print("avec version :" if prudent else "sans version :")
    print("   ", travailler(prudent))
