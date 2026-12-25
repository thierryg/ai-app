"""Un agent ne lit pas tout le dépôt : il cherche. Combien cela change-t-il ce qu'il doit lire ?"""
import pathlib
import re

DEPOT = pathlib.Path(__file__).resolve().parents[1]            # examples/31 : ce chapitre lui-même.
QUESTION, MOT = "Où décide-t-on qu'une remarque est « sans scénario » ?", "sans scénario"

fichiers = {p.relative_to(DEPOT): p.read_text(encoding="utf-8") for p in sorted(DEPOT.rglob("*.py")) if "corpus" not in p.parts}
jetons = lambda texte: len(re.findall(r"\w+|[^\w\s]", texte))  # Une approximation : un mot ou un signe.
print(QUESTION)
print(f"tout lire       {len(fichiers):3} fichiers   {sum(map(jetons, fichiers.values())):6} jetons environ")

lignes = [(f, n, l.strip()) for f, t in fichiers.items() for n, l in enumerate(t.splitlines(), 1) if MOT in l]
print(f"chercher le mot {len({f for f, _, _ in lignes}):3} fichiers   {sum(jetons(l) for _, _, l in lignes):6} jetons environ")
for f, n, l in lignes[:6]:
    print(f"    {f}:{n}: {l[:80]}")
