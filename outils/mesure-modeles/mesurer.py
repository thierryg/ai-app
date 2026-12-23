#!/usr/bin/env python3
"""Mesure de petits modèles servis par Ollama, pour choisir celui des TP.

Pour chaque modèle : vitesse, délai du premier jeton (TTFT), part chargée sur le
GPU, et réussite de tâches courtes représentatives du cursus.

    python3 mesurer.py --url http://127.0.0.1:11500 modele1 modele2 > resultats.json
"""
import argparse
import datetime
import json
import sys
import time
import urllib.request

OUTIL = {"type": "function", "function": {
    "name": "espace_disque",
    "description": "Donne l'espace libre d'un point de montage Linux",
    "parameters": {"type": "object", "required": ["chemin"],
                   "properties": {"chemin": {"type": "string"}}}}}

SCHEMA = {"type": "object", "required": ["service", "gravite"],
          "properties": {"service": {"type": "string"},
                         "gravite": {"type": "string", "enum": ["basse", "moyenne", "haute"]}}}


def appel(url, chemin, corps, delai=300):
    requete = urllib.request.Request(url + chemin, json.dumps(corps).encode(),
                                     {"Content-Type": "application/json"})
    return urllib.request.urlopen(requete, timeout=delai)


def discuter(url, modele, texte, **options):
    corps = {"model": modele, "stream": False, "think": False,
             "messages": [{"role": "user", "content": texte}],
             "options": {"temperature": 0, "seed": 1, "num_ctx": 4096, "num_predict": 300}}
    corps.update(options)
    try:
        return json.load(appel(url, "/api/chat", corps))
    except urllib.error.HTTPError as erreur:
        if erreur.code != 400 or "think" not in corps:
            raise
        corps.pop("think")  # Les modèles sans mode de réflexion refusent ce champ.
        return json.load(appel(url, "/api/chat", corps))


def vitesse(url, modele):
    """TTFT et débit, modèle déjà chargé, sur trois passages : on garde la médiane."""
    ttft, debit = [], []
    for essai in range(3):
        debut, premier = time.perf_counter(), None
        corps = {"model": modele, "stream": True, "keep_alive": "5m",
                 "prompt": f"Essai {essai}. Explique en français le rôle d'un ordonnanceur de processus.",
                 "options": {"temperature": 0, "num_ctx": 4096, "num_predict": 200}}
        for ligne in appel(url, "/api/generate", corps):
            bloc = json.loads(ligne)
            if premier is None and (bloc.get("response") or bloc.get("thinking")):
                premier = time.perf_counter() - debut
            if bloc.get("done"):
                debit.append(bloc["eval_count"] / (bloc["eval_duration"] / 1e9))
        ttft.append(premier or 0)
    return round(sorted(ttft)[1] * 1000), round(sorted(debit)[1], 1)


def taches(url, modele):
    """Cinq vérifications automatiques, répétées sur des formulations différentes."""
    resultats = {}
    notes = []
    for question, attendu in [("Quel est l'espace libre sur /var ?", "/var"),
                              ("Reste-t-il de la place dans /home ?", "/home"),
                              ("Vérifie le disque monté sur /srv/data.", "/srv/data")]:
        message = discuter(url, modele, question, tools=[OUTIL])["message"]
        appels = message.get("tool_calls") or []
        notes.append(bool(appels) and appels[0]["function"]["arguments"].get("chemin") == attendu)
    resultats["appel_outil"] = f"{sum(notes)}/3"

    message = discuter(url, modele, "Bonjour, comment vas-tu ?", tools=[OUTIL])["message"]
    resultats["outil_non_abusif"] = not message.get("tool_calls")

    notes = []
    for alerte, service in [("ALERTE CRITIQUE : nginx ne répond plus depuis 10 minutes", "nginx"),
                            ("CRITIQUE : postgresql est arrêté, production bloquée", "postgresql"),
                            ("URGENT : le service sshd est tombé sur tous les serveurs", "sshd")]:
        texte = discuter(url, modele, "Extrais le service et la gravité de : " + alerte,
                         format=SCHEMA)["message"]["content"]
        try:
            objet = json.loads(texte)
            notes.append(service in objet["service"].lower() and objet["gravite"] == "haute")
        except (ValueError, KeyError):
            notes.append(False)
    resultats["json"] = f"{sum(notes)}/3"

    contexte = ("Document : la sauvegarde du serveur Hermès a lieu chaque mardi à 3 h 40. "
                "Le responsable est l'équipe Azur.\n")
    texte = discuter(url, modele, contexte + "D'après le document, quand a lieu la sauvegarde d'Hermès ? "
                     "Réponds en une phrase.")["message"]["content"]
    resultats["reponse_ancree"] = "mardi" in texte.lower() and "40" in texte
    texte = discuter(url, modele, contexte + "Quel est le modèle de processeur d'Hermès ? Si le document ne le "
                     "dit pas, réponds exactement : INCONNU")["message"]["content"]
    resultats["refus_hors_contexte"] = "INCONNU" in texte.upper()
    return resultats


def decharger(url, modele):
    """Libère le modèle et attend que la mémoire GPU soit rendue, sinon le suivant part sur le CPU."""
    appel(url, "/api/generate", {"model": modele, "keep_alive": 0}).read()
    for _ in range(40):
        with urllib.request.urlopen(url + "/api/ps") as reponse:
            if not json.load(reponse)["models"]:
                break
        time.sleep(0.5)
    time.sleep(2)


def main():
    analyseur = argparse.ArgumentParser(description=__doc__)
    analyseur.add_argument("--url", default="http://127.0.0.1:11434")
    analyseur.add_argument("modeles", nargs="+")
    options = analyseur.parse_args()
    lignes = []
    for modele in options.modeles:
        try:
            discuter(options.url, modele, "Bonjour")  # Chargement, hors mesure.
            ttft, debit = vitesse(options.url, modele)
            with urllib.request.urlopen(options.url + "/api/ps") as reponse:
                etat = next(m for m in json.load(reponse)["models"] if m["name"] == modele)
            ligne = {"modele": modele, "ttft_ms": ttft, "jetons_par_s": debit,
                     "memoire_mio": etat["size"] >> 20,
                     "part_gpu": round(etat["size_vram"] / etat["size"], 2),
                     **taches(options.url, modele)}
        except Exception as erreur:  # Un modèle en échec ne doit pas arrêter la série.
            ligne = {"modele": modele, "erreur": f"{type(erreur).__name__}: {erreur}"}
        finally:
            try:
                decharger(options.url, modele)
            except OSError:
                pass
        print(ligne, file=sys.stderr)
        lignes.append(ligne)
    json.dump({"date": datetime.date.today().isoformat(), "contexte": 4096, "mesures": lignes},
              sys.stdout, ensure_ascii=False, indent=2)


if __name__ == "__main__":
    main()
