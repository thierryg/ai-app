"""Extraction d'incidents : six stratégies comparées sur les mêmes messages.

    LLM_BASE_URL=http://127.0.0.1:11700/v1 python3 extraire.py modele [strategie …]
"""
import collections
import concurrent.futures
import json
import os
import pathlib
import sys
import time
import urllib.request

ICI = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(ICI.parents[1] / "solution/python3"))
from client import CONSIGNE, valider  # noqa: E402

SCHEMA = json.loads((ICI.parents[1] / "donnees/incident.schema.json").read_text(encoding="utf-8"))
FORMATS = {
    "libre": None,
    "json": {"type": "json_object"},
    "schema": {"type": "json_schema", "json_schema": {"name": "incident", "strict": True, "schema": SCHEMA}},
}
FORMATS["schema+ancrage"] = FORMATS["schema"]
# Même schéma, mais un nom d'hôte s'écrit « lettres-chiffres » : le texte "null" devient impossible à générer.
MOTIF = json.loads(json.dumps(FORMATS["schema"]))
MOTIF["json_schema"]["schema"]["properties"]["hote"] = {
    "anyOf": [{"type": "string", "pattern": "^[a-z]{1,12}-[0-9]{1,3}$"}, {"type": "null"}]}
FORMATS["motif+ancrage"] = MOTIF
FORMATS["exemples+ancrage"] = FORMATS["schema"]
# Deux échanges inventés, absents des messages à traiter : l'un avec tous les champs, l'autre sans hôte ni port.
EXEMPLES = [
    ("Memcached ralentit sur mem-6, port 11211, mais le site répond.",
     {"service": "Memcached", "gravite": "moyenne", "hote": "mem-6", "port": 11211}),
    ("Changer un jour l'icône du portail, rien ne presse.",
     {"service": "portail", "gravite": "basse", "hote": None, "port": None})]


def appeler(modele, messages, format_):
    corps = {"model": modele, "messages": messages, "temperature": 0, "max_completion_tokens": 200}
    if format_:
        corps["response_format"] = format_
    requete = urllib.request.Request(os.environ["LLM_BASE_URL"] + "/chat/completions", json.dumps(corps).encode(),
                                     {"Content-Type": "application/json"})
    with urllib.request.urlopen(requete, timeout=60) as reponse:
        recu = json.load(reponse)
    return recu["choices"][0]["message"]["content"], recu["choices"][0]["finish_reason"], recu["usage"]


def ancrer(objet, message):
    """Une valeur extraite doit se trouver dans le message. Un schéma ne peut pas exprimer cette règle."""
    if objet["hote"] is not None and objet["hote"].lower() not in message.lower():
        raise ValueError(f"hote : « {objet['hote']} » est absent du message, mets la valeur null sans guillemets")
    if objet["port"] is not None and str(objet["port"]) not in message:
        raise ValueError("port : ce nombre est absent du message, mets null")


def traiter(modele, strategie, cas):
    """Un message : appel, contrôle, une seule correction, sinon une personne décide."""
    messages = [{"role": "system", "content": CONSIGNE + " Réponds en JSON."},
                {"role": "user", "content": cas["message"]}]
    if strategie.startswith("exemples"):
        messages[1:1] = [m for question, objet in EXEMPLES for m in (
            {"role": "user", "content": question},
            {"role": "assistant", "content": json.dumps(objet, ensure_ascii=False)})]
    jetons, premier = 0, None
    for essai in (1, 2):
        texte, fin, usage = appeler(modele, messages, FORMATS[strategie])
        jetons += usage["total_tokens"]
        try:
            if fin != "stop":
                raise ValueError(f"réponse incomplète ({fin})")
            objet = valider(texte)
            if strategie.endswith("ancrage"):
                ancrer(objet, cas["message"])
            return {"etat": "accepté" if essai == 1 else "corrigé", "objet": objet, "jetons": jetons,
                    "motif": premier}
        except ValueError as erreur:
            premier = premier or (str(erreur) if "Expecting" not in str(erreur) else "JSON illisible")
            messages += [{"role": "assistant", "content": texte},
                         {"role": "user", "content": f"Réponse refusée : {erreur}. Renvoie seulement le JSON corrigé."}]
    return {"etat": "humain", "objet": None, "jetons": jetons, "motif": premier}


def principal():
    modele, *choix = sys.argv[1:]
    cas = [json.loads(ligne) for ligne in (ICI / "messages.jsonl").read_text(encoding="utf-8").splitlines()]
    print(f"{'stratégie':16} accepté corrigé humain   hôte  port  gravité   jetons  durée")
    for strategie in choix or FORMATS:
        debut = time.perf_counter()
        with concurrent.futures.ThreadPoolExecutor(4) as groupe:
            resultats = list(groupe.map(lambda c: traiter(modele, strategie, c), cas))
        duree = time.perf_counter() - debut
        etats = collections.Counter(r["etat"] for r in resultats)
        justes = {champ: sum(bool(r["objet"]) and r["objet"][champ] == c["attendu"][champ]
                             for r, c in zip(resultats, cas)) for champ in ("hote", "port", "gravite")}
        print(f"{strategie:16} {etats['accepté']:7} {etats['corrigé']:7} {etats['humain']:6}  "
              f"{justes['hote']:5} {justes['port']:5} {justes['gravite']:8} {sum(r['jetons'] for r in resultats):8}"
              f" {duree:5.1f} s")
        for motif, nombre in collections.Counter(r["motif"] for r in resultats if r["motif"]).most_common(3):
            print(f"{'':16} {nombre} × {motif[:70]}")
        if os.environ.get("DETAIL"):
            for r, c in zip(resultats, cas):
                if r["objet"] != c["attendu"]:
                    print("   ", c["message"][:60], "→", json.dumps(r["objet"], ensure_ascii=False))


if __name__ == "__main__":
    principal()
