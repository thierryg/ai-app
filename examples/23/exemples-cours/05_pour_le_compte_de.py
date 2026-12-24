"""Un rôle dit QUOI. Il faut aussi dire POUR QUI. Même attaque, trois façons de donner les droits."""
FICHES = {"C-101": "Léa", "C-204": "Karim"}
SESSION = {"utilisateur": "nadia", "role": "support", "client": "C-101"}


def compte_unique(session, client):                            # L'agent a la clé de la base. Il peut donc tout lire.
    return True


def par_role(session, client):                                 # RBAC : le support lit les fiches. Toutes les fiches.
    return session["role"] == "support"


def par_attribut(session, client):                             # ABAC : le support lit LA fiche du dossier ouvert.
    return session["role"] == "support" and client == session["client"]


if __name__ == "__main__":
    print(f"{'droits':16} {'son client':12} client d'un autre dossier")
    for regle in (compte_unique, par_role, par_attribut):
        print(f"{regle.__name__:16} " + " ".join(f"{FICHES[c] if regle(SESSION, c) else 'refusé':12}" for c in FICHES))
