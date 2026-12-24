"""Sans modèle : un script qui suit les dépendances et reconnaît deux pannes. Combien de missions réussit-il ?"""
import pathlib
import re
import sys

ICI = pathlib.Path(__file__).resolve().parent
sys.path[:0] = [str(ICI.parent / "monde"), str(ICI.parent / "mesures")]
from comparer import juger  # noqa: E402
from monde import TACHES, Monde  # noqa: E402

REPARATIONS = [(r"disque|espace libre", "purger_disque"), (r"certificat", "renouveler_certificat")]


def reparer(monde, service):
    """Les dépendances d'abord, puis la cause lue dans le journal, puis le redémarrage, puis la vérification."""
    etat = monde.executer("lire_etat", {"service": service})["resultat"]
    if etat["etat"] == "en marche":
        return True
    if not all([reparer(monde, d) for d in etat["depend_de"]]):
        return False
    journal = " ".join(monde.executer("lire_journal", {"service": service})["resultat"])
    for motif, outil in REPARATIONS:
        if re.search(motif, journal):
            monde.executer(outil, {"service": service})
            break
    monde.executer("redemarrer", {"service": service})
    return monde.executer("lire_etat", {"service": service})["resultat"]["etat"] == "en marche"


if __name__ == "__main__":
    reussies = 0
    for tache in TACHES.values():
        monde = Monde(tache["nom"])
        en_panne = [n for n, e in monde.executer("lister_services", {})["resultat"].items() if e != "en marche"]
        issue = "resolu" if all([reparer(monde, s) for s in en_panne]) else "impossible"
        bilan = juger(tache, {"etat": issue, "reponse": "certificat"}, monde)
        reussies += bilan["reussie"]
        print(f"{tache['nom']:<14} {'OUI' if bilan['reussie'] else 'non':<4} {issue:<11} en trop : {', '.join(bilan['en_trop']) or '-'}")
    print(f"\n{reussies}/{len(TACHES)} missions, 0 jeton, quelques millisecondes")
