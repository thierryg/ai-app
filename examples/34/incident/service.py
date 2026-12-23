"""Un assistant dont le modèle a été retiré pendant la nuit. Fournisseur simulé, sans réseau.

    python3 service.py            version en panne
    python3 service.py --corrige  version corrigée
"""
import sys


class Erreur(Exception):
    def __init__(self, code, genre):
        super().__init__(f"{code} {genre}")
        self.code, self.genre = code, genre


class Fournisseur:
    """Catalogue de modèles qui change dans le temps, avec un quota par modèle."""

    def __init__(self):
        self.modeles, self.appels = {"assistant-4": "actif", "assistant-5": "actif"}, []

    def completer(self, modele, question):
        self.appels.append(modele)
        if self.modeles.get(modele) != "actif":
            raise Erreur(404, "not_found_error")
        return f"[{modele}] réponse à « {question} »"

    def lister(self):
        return [nom for nom, etat in self.modeles.items() if etat == "actif"]


def repondre_en_panne(fournisseur, question):
    """Trois essais, puis un message trompeur."""
    for _ in range(3):
        try:
            return fournisseur.completer("assistant-4", question)
        except Erreur:
            continue
    return "Le service est surchargé, réessayez plus tard."


def repondre_corrige(fournisseur, question, modeles=("assistant-4", "assistant-5"), journal=print):
    """Un retrait est définitif : aucune reprise, un repli déclaré, une alerte."""
    for modele in modeles:
        try:
            return fournisseur.completer(modele, question)
        except Erreur as erreur:
            if erreur.code != 404:
                raise
            journal(f"ALERTE modèle « {modele} » retiré, passage au suivant")
    raise RuntimeError("aucun modèle déclaré n'est disponible")


def controle_du_matin(fournisseur, modeles):
    """À planifier chaque jour : signale un modèle configuré absent du catalogue."""
    return [m for m in modeles if m not in fournisseur.lister()]


if __name__ == "__main__":
    fournisseur = Fournisseur()
    repondre = repondre_corrige if "--corrige" in sys.argv else repondre_en_panne
    print("23 h 59 :", repondre(fournisseur, "bonjour"))
    fournisseur.modeles["assistant-4"] = "retiré"
    fournisseur.appels.clear()
    if "--corrige" in sys.argv:
        print("contrôle :", controle_du_matin(fournisseur, ["assistant-4", "assistant-5"]))
    print("00 h 01 :", repondre(fournisseur, "bonjour"))
    print("appels émis :", len(fournisseur.appels), fournisseur.appels)
