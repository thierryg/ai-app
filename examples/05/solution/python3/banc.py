"""Banc de mesure d'un serveur de modèles : temps du premier jeton et débit, sans bibliothèque."""
import concurrent.futures
import http.client
import json
import os
import statistics
import sys
import time
import urllib.parse


class Echec(Exception):
    """Une requête qui ne compte pas dans les mesures, avec sa raison."""


def mesurer(base, demande):
    corps = json.dumps({"model": demande["modele"], "max_tokens": demande["max_jetons"], "temperature": 0, "stream": True,
                        "stream_options": {"include_usage": True},
                        "messages": [{"role": "user", "content": demande["prompt"]}]})
    adresse = urllib.parse.urlsplit(base)
    connexion = http.client.HTTPConnection(adresse.hostname, adresse.port or 80, timeout=demande.get("delai_s", 120))
    premier = dernier = jetons = None
    try:
        debut = time.perf_counter()                       # Horloge monotone : l'heure du système peut reculer.
        connexion.request("POST", adresse.path + "/chat/completions", corps, {"Content-Type": "application/json"})
        reponse = connexion.getresponse()
        if reponse.status != 200:
            raise Echec(f"http_{reponse.status}")
        for ligne in reponse:
            if not ligne.startswith(b"data:"):
                continue
            donnee = ligne[5:].strip()
            if donnee == b"[DONE]":
                break
            bloc = json.loads(donnee)
            if bloc.get("usage"):
                jetons = bloc["usage"]["completion_tokens"]
            for choix in bloc.get("choices", []):
                delta = choix.get("delta", {})            # Le premier bloc ne porte souvent que le rôle.
                if delta.get("content") or delta.get("reasoning_content") or delta.get("reasoning"):
                    dernier = time.perf_counter()
                    premier = premier or dernier
        else:
            raise Echec("coupure")                        # La boucle s'est vidée sans jamais voir [DONE].
    except TimeoutError:
        raise Echec("delai") from None
    except (OSError, http.client.HTTPException, json.JSONDecodeError):
        raise Echec("coupure") from None
    finally:
        connexion.close()
    if premier is None or not jetons:
        raise Echec("vide")
    ecriture = dernier - premier
    return {"ttft_ms": (premier - debut) * 1000, "jetons": jetons,
            "debit": (jetons - 1) / ecriture if jetons > 1 and ecriture > 0 else None}


def resumer(valeurs):
    valeurs = [v for v in valeurs if v is not None]
    return {"mediane": statistics.median(valeurs), "min": min(valeurs), "max": max(valeurs)} if valeurs else None


def banc(base, demande):
    for _ in range(demande["chauffe"]):
        try:
            mesurer(base, demande)
        except Echec:
            pass                                          # La chauffe n'est jamais comptée, même ratée.
    mesures, echecs = [], {}
    debut = time.perf_counter()
    with concurrent.futures.ThreadPoolExecutor(demande["simultanees"]) as executeur:
        for futur in [executeur.submit(mesurer, base, demande) for _ in range(demande["passages"])]:
            try:
                mesures.append(futur.result())
            except Echec as raison:
                echecs[str(raison)] = echecs.get(str(raison), 0) + 1
    duree = time.perf_counter() - debut
    return {"reussies": len(mesures), "echecs": echecs, "ttft_ms": resumer([m["ttft_ms"] for m in mesures]),
            "debit": resumer([m["debit"] for m in mesures]), "debit_total": sum(m["jetons"] for m in mesures) / duree}


if __name__ == "__main__":
    try:
        demande = json.load(sys.stdin)
        if min(demande["passages"], demande["simultanees"], demande["max_jetons"]) < 1 or demande["chauffe"] < 0:
            raise ValueError("nombres invalides")
        base = os.environ["LLM_BASE_URL"]
        if not isinstance(demande["modele"], str) or not isinstance(demande["prompt"], str):
            raise TypeError("modele et prompt sont des textes")
    except (ValueError, KeyError, TypeError) as erreur:
        print(f"demande invalide : {erreur!r}", file=sys.stderr)
        sys.exit(2)
    resultat = banc(base.rstrip("/"), demande)
    print(json.dumps(resultat))
    sys.exit(0 if resultat["reussies"] else 1)
