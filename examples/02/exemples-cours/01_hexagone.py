"""Architecture hexagonale en miniature : le domaine décrit son besoin, les adaptateurs le remplissent."""
import json
import os
import urllib.request
from typing import Protocol


# --- Domaine : aucune trace de HTTP, de JSON ou d'un fournisseur ---
class Modele(Protocol):  # Le « port » : ce dont le domaine a besoin, dit avec ses mots.
    def completer(self, consigne: str) -> str: ...


class TexteTropLong(Exception):
    pass


def resumer(texte: str, modele: Modele) -> str:
    if len(texte) > 1000:  # Règle métier, testable sans réseau.
        raise TexteTropLong(f"{len(texte)} caractères, maximum 1000")
    return modele.completer(f"Résume : {texte}").strip()


# --- Adaptateurs : les détails techniques ---
class ModeleHttp:
    def __init__(self, base):
        self.base = base

    def completer(self, consigne):
        corps = json.dumps({"model": "faux-llm-1", "messages": [{"role": "user", "content": consigne}]}).encode()
        requete = urllib.request.Request(self.base + "/chat/completions", corps, {"Content-Type": "application/json"})
        with urllib.request.urlopen(requete, timeout=30) as reponse:
            return json.load(reponse)["choices"][0]["message"]["content"]


class ModeleEnMemoire:
    def completer(self, consigne):
        return f"  [{len(consigne)} caractères reçus]  "


if __name__ == "__main__":  # Seul endroit où l'on choisit les pièces à assembler.
    print("mémoire :", resumer("Un texte.", ModeleEnMemoire()))
    print("HTTP    :", resumer("Un texte.", ModeleHttp(os.environ["LLM_BASE_URL"])))
