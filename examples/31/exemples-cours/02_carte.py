"""La carte d'un dépôt : les noms et les documentations, sans les corps. C'est ce qu'un agent lit en premier."""
import ast
import pathlib
import re

DEPOT = pathlib.Path(__file__).resolve().parents[1] / "workflows" / "correction" / "depot"


def carte(source):
    lignes = []
    for noeud in ast.parse(source).body:
        if isinstance(noeud, ast.FunctionDef | ast.ClassDef):
            arguments = f"({', '.join(a.arg for a in noeud.args.args)})" if isinstance(noeud, ast.FunctionDef) else ""
            documentation = (ast.get_docstring(noeud) or "").split("\n")[0]
            lignes.append(f"  {noeud.name}{arguments}  {documentation}")
    return "\n".join(lignes)


jetons = lambda texte: len(re.findall(r"\w+|[^\w\s]", texte))
complet = resume = 0
for fichier in sorted(DEPOT.glob("*.py")):
    source = fichier.read_text(encoding="utf-8")
    complet, resume = complet + jetons(source), resume + jetons(carte(source))
    print(fichier.name + "\n" + carte(source))
print(f"\ncode complet : {complet} jetons environ, carte : {resume}")
