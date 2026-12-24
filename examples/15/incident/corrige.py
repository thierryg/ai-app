"""Deux barrières. La première supprime la cause. La seconde arrête la faute suivante, celle que personne n'a encore écrite."""
import contextvars
from concurrent.futures import ThreadPoolExecutor

from assistant import MEMOIRE, modele


class MelangeDeMemoires(RuntimeError):
    pass


def lire_souvenir(utilisateur):                                  # 1. L'identité est un paramètre obligatoire.
    return {"proprietaire": utilisateur, "texte": MEMOIRE[utilisateur]}


def envoyer(demandeur, souvenirs):
    """2. Dernier contrôle avant de fabriquer le contexte : chaque souvenir dit à qui il est."""
    for souvenir in souvenirs:
        if souvenir["proprietaire"] != demandeur:
            raise MelangeDeMemoires(f"souvenir de {souvenir['proprietaire']} pour {demandeur}")
    return [s["texte"] for s in souvenirs]


def repondre(utilisateur):
    modele("Reformule la question.")
    return {"demandeur": utilisateur, "souvenir_rendu": envoyer(utilisateur, [lire_souvenir(utilisateur)])[0]}


# Si passer l'identité partout est vraiment impossible : une variable de CONTEXTE, propre à chaque demande.
courant = contextvars.ContextVar("utilisateur")                  # Pas de valeur par défaut : l'oublier lève une erreur.


def repondre_avec_contexte(utilisateur):
    jeton = courant.set(utilisateur)
    try:
        modele("Reformule la question.")
        return {"demandeur": utilisateur, "souvenir_rendu": MEMOIRE[courant.get()]}
    finally:
        courant.reset(jeton)


def ensemble(fonction, ouvriers=12, demandes=60):
    with ThreadPoolExecutor(ouvriers) as fils:
        return list(fils.map(fonction, [f"client{1 + i % 12:02d}" for i in range(demandes)]))
