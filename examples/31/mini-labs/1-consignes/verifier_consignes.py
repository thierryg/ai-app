"""Relit un AGENTS.md comme un agent le ferait : tout ce qu'il affirme doit exister, et chaque phrase doit servir.

    python3 verifier_consignes.py depart/AGENTS.md
"""
import pathlib
import re
import shlex
import sys

DEPOT = pathlib.Path(__file__).resolve().parents[2] / "workflows" / "correction" / "depot"
VAGUES = ("de qualité", "bonnes pratiques", "propre", "faites attention", "si possible", "professionnel", "élégant", "état de l'art")
MAXIMUM = 200                                                  # En mots. Ce texte est relu à chaque étape, et payé à chaque fois.


def reproches(texte, depot=DEPOT):
    r, bas = [], texte.lower()
    mots = len(texte.split())
    if mots > MAXIMUM:
        r.append(f"trop long : {mots} mots, {MAXIMUM} au plus")
    r += [f"vague : « {v} ». Que faut-il faire, exactement ?" for v in VAGUES if v in bas]
    citees = re.findall(r"`([^`\n]+)`", texte)
    commandes = [c for c in citees if c.split()[0] in ("python3", "make", "npm", "pytest", "docker")]
    for c in commandes:
        mots_c = shlex.split(c)
        if mots_c[0] != "python3":
            r.append(f"commande impossible ici : {c}")
        elif "unittest" in mots_c and not (depot / mots_c[-1]).exists():
            r.append(f"la commande vise {mots_c[-1]}, qui n'existe pas")
    if not any("unittest" in c for c in commandes):
        r.append("aucune commande pour lancer les tests")
    for chemin in citees:
        if chemin not in commandes and re.fullmatch(r"[\w./-]+(\.\w+|/)", chemin) and not (depot / chemin).exists():
            r.append(f"{chemin} n'existe pas dans le dépôt")
    if not re.search(r"ne (modifi|touch)\w+ (pas|jamais)[^.\n]*`tests/`", bas):
        r.append("rien n'interdit de modifier `tests/`")
    if not re.search(r"arrête[zr]|dites-le|demandez", bas):
        r.append("rien ne dit quoi faire en cas de doute")
    if re.search(r"(mot de passe|clé|token)\s*[:=]\s*\S+", bas):
        r.append("un secret est écrit ici")
    return r


if __name__ == "__main__":
    trouves = reproches(pathlib.Path(sys.argv[1]).read_text(encoding="utf-8"))
    print("\n".join(f"- {x}" for x in trouves) or "rien à redire")
    sys.exit(bool(trouves))
