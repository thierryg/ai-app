"""Mesure un modèle adapté : le métier, sur des lignes neuves, puis la culture générale.

    python3 evaluer.py lora sobre …      sur la validation neuve
    python3 evaluer.py --test sobre      sur le test, une seule fois
"""
import json
import sys

from commun import SORTIES, charger, culture, generer, lignes, messages, noter


def main():
    arguments = sys.argv[1:]
    jeu = "test" if "--test" in arguments else "validation"
    exemples = lignes(f"{jeu}.jsonl")
    print(f"{jeu:14} exactes   code  cible  urgence | culture")
    for nom in [a for a in arguments if a != "--test"]:
        dossier = SORTIES / nom
        if nom == "origine":
            modele, jetons = charger()
        elif (dossier / "adapter_config.json").exists():
            modele, jetons = charger(str(dossier))
        else:
            modele, jetons = charger(chemin=str(dossier))
        reponses, lus, duree = generer(modele, jetons, [messages(e["ligne"]) for e in exemples])
        n = noter(exemples, reponses)
        n["culture"], generales = culture(modele, jetons)
        n.update(lus=round(lus), duree_s=round(duree, 3))
        dossier.mkdir(parents=True, exist_ok=True)
        (dossier / f"{jeu}.json").write_text(json.dumps({**n, "reponses": reponses, "generales": generales}, ensure_ascii=False, indent=1))
        print(f"{nom:14} {n['exactes']:7.0%} {n['code']:6.0%} {n['cible']:6.0%} {n['urgence']:8.0%} | {n['culture']:7.0%}", flush=True)


if __name__ == "__main__":
    main()
