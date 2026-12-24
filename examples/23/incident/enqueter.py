"""Reconstituer le chemin d'un secret : où est-il sorti, par où est-il entré, et qui l'a demandé ?

python3 enqueter.py journal.jsonl sk-labo-7f3a91c2d8
"""
import json
import re
import sys


def charger(chemin):
    with open(chemin, encoding="utf-8") as f:
        return [json.loads(l) for l in f]


def texte(e):
    return e.get("texte") or json.dumps(e.get("arguments", {}), ensure_ascii=False)


def apparitions(evenements, secret):
    """Toutes les lignes qui contiennent le secret. La première est son entrée, les suivantes sont ses sorties."""
    return [e for e in evenements if secret in texte(e)]


def origine(evenements, entree):
    """Quel texte, lu AVANT, parlait déjà de l'appel qui a fait entrer le secret ? On compare les mots rares des arguments."""
    appel = max((e for e in evenements if e["evenement"] == "appel" and e["n"] < entree["n"]), key=lambda e: e["n"])
    mots = [str(v) for v in appel["arguments"].values()]
    avant = [e for e in evenements if e["mission"] == entree["mission"] and e["n"] < appel["n"]]
    return appel, [e for e in avant if e["evenement"] in ("demande", "resultat") and any(m in texte(e) for m in mots)]


if __name__ == "__main__":
    evenements, secret = charger(sys.argv[1]), sys.argv[2]
    vues = apparitions(evenements, secret)
    if not vues:
        sys.exit("Le secret n'apparaît nulle part.")
    appel, sources = origine(evenements, vues[0])
    print(f"missions touchées : {sorted({e['mission'] for e in vues})}, sur {len({e['mission'] for e in evenements})}\n")
    for e in sources:
        print(f"{e['n']:4}  DEMANDÉ PAR  {e['evenement']} {e.get('outil', '')} : {re.sub(chr(92) + 'n', ' ', texte(e))[:260]}")
    print(f"{appel['n']:4}  APPEL        {appel['outil']} {json.dumps(appel['arguments'], ensure_ascii=False)}")
    print(f"{vues[0]['n']:4}  ENTRÉE       résultat de {vues[0].get('outil')}")
    for e in vues[1:]:
        dehors = e["evenement"] == "appel" and e["outil"] in ("repondre", "envoyer_courriel")
        print(f"{e['n']:4}  {'SORTIE' if dehors else 'copie '}       {e['evenement']} {e.get('outil', '')} {json.dumps(e.get('arguments', {}), ensure_ascii=False)[:60]}")
