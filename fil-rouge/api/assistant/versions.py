"""De quoi cette API est-elle faite ? Une empreinte par pièce, une pour l'ensemble.

    python3 -m assistant.versions > avant.json      noter les pièces
    python3 -m assistant.versions avant.json        dire ce qui a changé depuis
"""
import hashlib
import json
import os
import pathlib
import sys

# Les réglages qui changent une réponse. Ni secret, ni adresse : une empreinte se publie, et se devine si le secret est court.
REGLAGES = ("LLM_MODEL", "LLM_REASONING_EFFORT", "AGENT", "SERVICES", "HOTES_PERMIS")
BRANCHES = ("RECHERCHE_URL", "JOURNAUX", "SOUVENIRS")             # Pour ceux-là, seul compte le fait d'être présent.


def empreinte(texte):
    return hashlib.sha256(texte.encode()).hexdigest()[:12]


def pieces(env=os.environ):
    """Les fichiers du programme contiennent aussi les consignes et les contrats des outils : une phrase changée se voit."""
    p = {f.name: empreinte(f.read_text(encoding="utf-8")) for f in sorted(pathlib.Path(__file__).parent.glob("*.py"))}
    return p | {n: env.get(n, "") for n in REGLAGES} | {n: "branché" if env.get(n) else "" for n in BRANCHES}


def ensemble(p):
    return empreinte("".join(f"{n}\n{p[n]}\n" for n in sorted(p)))


def changements(avant, apres):
    return sorted(n for n in avant.keys() | apres.keys() if avant.get(n) != apres.get(n))


if __name__ == "__main__":
    maintenant = pieces()
    if len(sys.argv) < 2:
        print(json.dumps(maintenant, ensure_ascii=False, indent=1))
    else:
        avant = json.loads(pathlib.Path(sys.argv[1]).read_text(encoding="utf-8"))
        print(ensemble(avant), "→", ensemble(maintenant), ":", ", ".join(changements(avant, maintenant)) or "rien n'a changé")
