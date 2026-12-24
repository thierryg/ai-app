"""Mini-lab 1 : écrire la carte d'un agent qui traduit des comptes rendus, du français vers l'anglais et l'espagnol."""


def carte(url):
    """Rend la carte. L'agent parle A2A 1.0 en JSON-RPC, exige un jeton Bearer, ne sait pas diffuser en continu."""
    return {"name": "traducteur", "url": url, "skills": ["traduire"]}                # À corriger : c'est une carte d'avant la 1.0.


def choisir(cartes, etiquette):
    """Rend l'adresse JSON-RPC 1.0 du premier agent qui porte cette étiquette, ou None."""
    return None                                                                     # À compléter.
