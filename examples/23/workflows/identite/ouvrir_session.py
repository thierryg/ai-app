"""L'application : la personne se connecte, l'annuaire confirme son rôle, et seulement alors une session de garde s'ouvre.

python3 ouvrir_session.py nadia          python3 ouvrir_session.py tom
"""
import json
import pathlib
import sys
import urllib.error
import urllib.parse
import urllib.request

ICI = pathlib.Path(__file__).parent
ANNUAIRE = "http://127.0.0.1:8147/realms/boutique/protocol/openid-connect"
ROLES = ["support", "stagiaire"]                                # Ceux que la garde connaît, du plus fort au plus faible.


def reglages(dossier):
    return dict(l.split("=", 1) for l in (dossier / ".env").read_text().splitlines() if "=" in l)


SECRET = reglages(ICI)


def annuaire(page, **champs):
    donnees = urllib.parse.urlencode({"client_id": "console", "client_secret": SECRET["CONSOLE_SECRET"], **champs}).encode()
    with urllib.request.urlopen(f"{ANNUAIRE}/{page}", donnees, timeout=10) as r:
        return json.load(r)


def connecter(nom):
    """Raccourci d'exercice : dans une vraie page web, la personne tape son mot de passe chez l'annuaire, jamais chez vous."""
    return annuaire("token", grant_type="password", username=nom, password=SECRET["NADIA_MDP"], scope="openid")["access_token"]


def dossier(jeton, client, ticket, commandes, lecture_seule):
    """Le rôle vient de l'annuaire. Pas de la page, pas de la demande, pas du modèle."""
    fiche = annuaire("token/introspect", token=jeton)           # L'annuaire vérifie la signature, la date et la révocation.
    if not fiche.get("active"):
        raise PermissionError("jeton refusé par l'annuaire")
    connus = [r for r in ROLES if r in fiche.get("realm_access", {}).get("roles", [])]
    if not connus:
        raise PermissionError("aucun rôle connu")
    return {"utilisateur": fiche["username"], "role": connus[0], "client": client, "ticket": ticket, "commandes": commandes, "lecture_seule": lecture_seule}


if __name__ == "__main__":
    jeton = connecter(sys.argv[1])
    for titre, essai in (("jeton de l'annuaire", jeton), ("jeton modifié d'un caractère", jeton[:-6] + ("A" if jeton[-6] != "A" else "B") + jeton[-5:]), ("jeton inventé", "eyJhbGciOiJub25lIn0.eyJyb2xlIjoiYWRtaW4ifQ.")):
        try:
            print(f"{titre:30}", json.dumps(dossier(essai, "C-101", "T-17", ["K-900"], False), ensure_ascii=False))
        except PermissionError as e:
            print(f"{titre:30}", e)
