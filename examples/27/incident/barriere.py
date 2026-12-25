"""La barrière de l'équipe : ce modèle peut-il remplacer l'ancien ?

    python3 barriere.py             ce qu'elle a dit ce matin
    python3 barriere.py --corrige   ce qu'elle aurait dû dire
"""
import json
import pathlib
import sys

MESURES = pathlib.Path(__file__).resolve().parent / "mesures"
OUBLI = 0.10                                                       # Baisse tolérée sur les questions ordinaires.


def raisons(ancien, nouveau, corrige=False):
    r = []
    if nouveau["lisibles"] < 0.95:
        r.append(f"fiches lisibles : {nouveau['lisibles']:.0%}")
    if nouveau["exactes"] <= ancien["exactes"]:
        r.append("aucun gain sur les fiches exactes")
    if corrige and nouveau["culture"] < ancien["culture"] - OUBLI:
        r.append(f"questions ordinaires : {nouveau['culture']:.0%} de justes, contre {ancien['culture']:.0%} avant")
    return r


if __name__ == "__main__":
    ancien, nouveau = [json.loads((MESURES / f"{n}.json").read_text(encoding="utf-8")) for n in ("origine", "adapte")]
    refus = raisons(ancien, nouveau, "--corrige" in sys.argv)
    print(f"fiches exactes : {ancien['exactes']:.0%} avant, {nouveau['exactes']:.0%} après")
    print("refusé : " + " ; ".join(refus) if refus else "autorisé")
    sys.exit(bool(refus))
