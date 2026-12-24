"""La même double requête. La décision se prend une fois, et l'action porte le numéro de la demande."""
import threading

DEMANDE = {"id": "d-7", "etat": "en attente", "action": "écrire à 4800 clients"}
journal, envois, verrou = [], {}, threading.Lock()
ensemble = threading.Barrier(2)


def envoyer(cle):
    """Le service d'envoi reconnaît une clé déjà vue. Seconde barrière, si la première cède."""
    if cle not in envois:
        envois[cle] = "envoyé"
    return envois[cle]


def approuver(requete, par):
    ensemble.wait()
    with verrou:                                                 # En SQL : UPDATE … SET etat = 'approuvée' WHERE id = … AND etat = 'en attente'
        gagnant = DEMANDE["etat"] == "en attente"
        if gagnant:
            DEMANDE["etat"] = "approuvée"                        # Décider d'abord,
    if gagnant:
        envoyer(cle=DEMANDE["id"])                               # agir ensuite, au nom de la demande et non de la requête.
    journal.append("approuvée, message envoyé" if gagnant else "déjà approuvée : même réponse, aucun envoi")


if __name__ == "__main__":
    fils = [threading.Thread(target=approuver, args=(r, "ana")) for r in ("req-81", "req-82")]
    for f in fils:
        f.start()
    for f in fils:
        f.join()
    print("\n".join(sorted(journal)))
    print(f"… {len(envois)} envoi, demande {DEMANDE['id']} : {DEMANDE['etat']}")
