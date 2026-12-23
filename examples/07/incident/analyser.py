"""Isoler la retouche responsable : on annule chaque retouche, seule, à partir de la version en panne."""
import itertools
import json
import pathlib
import sys

ICI = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(ICI.parent / "solution/python3"))
import banc  # noqa: E402

RETOUCHES = ("titres", "deplacer", "exemples")


def rapport(actives):
    nom = "+".join(r for r in RETOUCHES if r in actives) or "reference"
    return json.loads((ICI / "rapports" / f"{nom}.json").read_text(encoding="utf-8"))


def annuler_une_a_une():
    """Version en panne, moins une retouche : combien de cas reviennent ?"""
    panne = rapport(RETOUCHES)
    return {r: banc.comparer(panne, rapport(set(RETOUCHES) - {r})) for r in RETOUCHES}


def effet_moyen(retouche):
    """Moyenne des quatre comparaisons où seule cette retouche change."""
    autres = [r for r in RETOUCHES if r != retouche]
    ecarts = [rapport({*fond, retouche})["reussis"] - rapport(set(fond))["reussis"]
              for n in range(3) for fond in itertools.combinations(autres, n)]
    return sum(ecarts) / len(ecarts), ecarts


if __name__ == "__main__":
    avant, apres = rapport(()), rapport(RETOUCHES)
    print(f"avant {avant['reussis']}/60, après {apres['reussis']}/60, hors format {apres['hors_format']}")
    print("\non annule   cas retrouvés  cas perdus   p")
    for retouche, c in annuler_une_a_une().items():
        print(f"{retouche:10} {len(c['gagnes']):12} {len(c['perdus']):11}   {c['p']}")
    print("\nretouche    effet moyen   selon le reste du prompt")
    for retouche in RETOUCHES:
        moyenne, ecarts = effet_moyen(retouche)
        print(f"{retouche:10} {moyenne:+10.1f}    {ecarts}")
