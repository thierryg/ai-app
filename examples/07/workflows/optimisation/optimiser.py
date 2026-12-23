"""Recherche automatique d'exemples, et surapprentissage mesuré.

    LLM_BASE_URL=http://127.0.0.1:11700/v1 LLM_MODEL=q8_0 python3 optimiser.py [essais]
"""
import json
import pathlib
import random
import statistics
import sys

ICI = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(ICI.parents[1] / "mesures"))
import banc_commun as commun  # noqa: E402
from techniques import ETIQUETTES, REGLES, banc  # noqa: E402


def proposer(vivier, hasard):
    """Un exemple par catégorie, dans un ordre au hasard : la recherche porte sur le choix et sur l'ordre."""
    choix = [hasard.choice([c for c in vivier if c["attendu"] == e]) for e in ETIQUETTES]
    hasard.shuffle(choix)
    return choix


def chercher(vivier, notation, test, essais, graine=7):
    """Garde le meilleur sur « notation ». Le test est calculé pour tous, afin de montrer l'écart : ne le faites pas."""
    hasard, bilan = random.Random(graine), []
    for _ in range(essais):
        exemples = proposer(vivier, hasard)
        prompt = banc.Prompt(REGLES, ETIQUETTES, exemples)
        bilan.append({"exemples": [e["id"] for e in exemples],
                      "notation": banc.evaluer(prompt, notation)["reussis"] / len(notation),
                      "test": banc.evaluer(prompt, test)["reussis"] / len(test)})
    return bilan


def principal():
    essais = int(sys.argv[1]) if len(sys.argv) > 1 else 20
    mise, test = commun.cas("mise-au-point"), commun.cas("test")
    vivier, notation = mise[0::2], mise[1::2]
    resultats = {}
    for nom, a, b in (("exemples et notation mélangés", mise, mise), ("exemples et notation séparés", vivier, notation)):
        bilan = resultats[nom] = chercher(a, b, test, essais)
        meilleur = max(bilan, key=lambda x: x["notation"])
        print(f"\n{nom}, {essais} candidats")
        print(f"  meilleur sur la notation : {meilleur['notation']:.0%}, et le même sur le test : {meilleur['test']:.0%}")
        print(f"  moyenne des candidats    : {statistics.mean(x['notation'] for x in bilan):.0%} en notation, "
              f"{statistics.mean(x['test'] for x in bilan):.0%} sur le test")
        print(f"  test, du pire au meilleur : {min(x['test'] for x in bilan):.0%} à {max(x['test'] for x in bilan):.0%}",
              flush=True)
    (ICI / "essais.json").write_text(json.dumps(resultats, ensure_ascii=False, indent=1) + "\n")


if __name__ == "__main__":
    principal()
