"""Peut-on mettre ce modèle en service ? Compare ses mesures à celles du modèle d'origine.

    python3 evaluer.py --test origine lora && python3 autoriser.py lora

Code de sortie 0 : oui. 1 : non, avec toutes les raisons.
"""
import collections
import json
import sys

from commun import CODES, SORTIES, lignes, lire

OUBLI, LISIBLES, PAR_CODE, GAIN = 0.10, 0.98, 0.40, 0.20


def raisons(exemples, origine, adapte):
    r = []
    if adapte["lisibles"] < LISIBLES:
        r.append(f"fiches lisibles : {adapte['lisibles']:.0%}, il en faut {LISIBLES:.0%}")
    if adapte["exactes"] < origine["exactes"] + GAIN:
        r.append(f"fiches exactes : {adapte['exactes']:.0%} contre {origine['exactes']:.0%} à l'origine, le gain ne paie pas l'effort")
    if adapte["culture"] < origine["culture"] - OUBLI:
        r.append(f"culture générale : {adapte['culture']:.0%} contre {origine['culture']:.0%} à l'origine, il a oublié")
    justes, total = collections.Counter(), collections.Counter(e["fiche"]["code"] for e in exemples)
    for e, reponse in zip(exemples, adapte["reponses"]):
        justes[e["fiche"]["code"]] += (lire(reponse) or {}).get("code") == e["fiche"]["code"]
    for code in CODES:
        if total[code] and justes[code] / total[code] < PAR_CODE:
            r.append(f"code {code} : {justes[code]} sur {total[code]} reconnus")
    return r


if __name__ == "__main__":
    mesures = [json.loads((SORTIES / nom / "test.json").read_text(encoding="utf-8")) for nom in ("origine", sys.argv[1])]
    refus = raisons(lignes("test.jsonl"), *mesures)
    print("refusé :\n   " + "\n   ".join(refus) if refus else "autorisé")
    sys.exit(bool(refus))
