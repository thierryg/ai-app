"""Un webhook reçu deux fois crée deux dossiers. python3 double.py"""
import threading
import time

DOSSIERS, ENVOIS_VUS, JOURNAL, DEBUT = [], set(), [], time.monotonic()


def noter(texte):
    JOURNAL.append(f"{time.monotonic() - DEBUT:4.1f} s  {texte}")


def modele(texte):
    time.sleep(1.5)                                              # Un modèle un peu lent, ce matin.
    return {"fournisseur": "Morel", "montant": 84.5}


def recevoir(envoi, document):
    """Le workflow. Il se protège des doublons : l'équipe y avait pensé."""
    if envoi in ENVOIS_VUS:
        noter(f"envoi {envoi} déjà vu, ignoré")
        return
    champs = modele(document["texte"])
    DOSSIERS.append({"id": document["id"], **champs})
    ENVOIS_VUS.add(envoi)
    noter(f"envoi {envoi} : dossier créé pour {document['id']}")


def expediteur(document, patience=1.0, essais=2):
    """Le logiciel de messagerie. Sans réponse après une seconde, il renvoie, comme son manuel l'annonce."""
    for n in range(essais):
        envoi = f"e-{n + 1}"
        noter(f"envoi {envoi} de {document['id']}")
        fil = threading.Thread(target=recevoir, args=(envoi, document))
        fil.start()
        fil.join(patience)
        if not fil.is_alive():
            return noter(f"envoi {envoi} : bien reçu")
        noter(f"envoi {envoi} : pas de réponse, je renvoie" if n + 1 < essais else f"envoi {envoi} : pas de réponse, j'abandonne")


if __name__ == "__main__":
    expediteur({"id": "d-114", "texte": "FACTURE 2026-114 …"})
    time.sleep(2)
    print("\n".join(JOURNAL))
    print(len(DOSSIERS), "dossiers pour", len({d["id"] for d in DOSSIERS}), "facture, 0 erreur")
