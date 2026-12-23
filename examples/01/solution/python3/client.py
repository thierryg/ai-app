"""Pose une question à un modèle par l'API « Chat Completions » et affiche la réponse."""
import http.client
import json
import os
import sys
import urllib.error
import urllib.request

# Un code de sortie par famille d'erreur : un script appelant peut réagir sans lire le texte.
USAGE, RESEAU, HTTP, REPONSE = 2, 3, 4, 5


class Echec(Exception):
    def __init__(self, code, message):
        super().__init__(message)
        self.code = code


def demander(base, modele, cle, question, delai=30):
    """Renvoie (texte, jetons en entrée, jetons en sortie)."""
    entetes = {"Content-Type": "application/json"}
    if cle:
        entetes["Authorization"] = f"Bearer {cle}"
    corps = {"model": modele, "messages": [{"role": "user", "content": question}]}
    if effort := os.environ.get("LLM_REASONING_EFFORT"):
        corps["reasoning_effort"] = effort  # « none » : réponse directe, sans raisonnement préalable.
    requete = urllib.request.Request(base + "/chat/completions", json.dumps(corps).encode(), entetes)
    try:
        with urllib.request.urlopen(requete, timeout=delai) as reponse:
            contenu = reponse.read()
    except urllib.error.HTTPError as erreur:  # À traiter avant OSError, dont elle hérite.
        with erreur:
            raise Echec(HTTP, f"le serveur a répondu HTTP {erreur.code}") from erreur
    except (OSError, http.client.HTTPException, ValueError) as erreur:
        raise Echec(RESEAU, f"serveur injoignable : {erreur}") from erreur
    try:
        objet = json.loads(contenu)
        texte = objet["choices"][0]["message"]["content"]
        usage = objet["usage"]
        if not isinstance(texte, str):
            raise TypeError("contenu absent")
        return texte, usage["prompt_tokens"], usage["completion_tokens"]
    except (ValueError, KeyError, IndexError, TypeError) as erreur:
        raise Echec(REPONSE, "réponse inattendue du serveur") from erreur


def principal():
    base = os.environ.get("LLM_BASE_URL")
    if len(sys.argv) != 2 or not base:
        raise Echec(USAGE, "usage : LLM_BASE_URL=http://hôte/v1 client \"question\"")
    texte, entree, sortie = demander(base, os.environ.get("LLM_MODEL", "faux-llm-1"),
                                     os.environ.get("LLM_API_KEY"), sys.argv[1])
    print(texte)
    print(f"jetons : {entree} en entrée, {sortie} en sortie", file=sys.stderr)


if __name__ == "__main__":
    try:
        principal()
    except Echec as echec:
        print(f"erreur : {echec}", file=sys.stderr)
        sys.exit(echec.code)
