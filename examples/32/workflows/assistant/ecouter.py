"""Ce que Whisper comprend, selon la taille du modèle, le bruit et les réglages. À lancer dans l'image « voix ».

    python3 ecouter.py bruits|silences|reglages [--json fichier]
"""
import argparse
import json
import pathlib
import sys
import time

import numpy as np

import voix

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2] / "exemples-cours"))
from importlib import import_module  # noqa: E402

erreurs = import_module("03_taux_d_erreur").erreurs
# Les phrases sont dites par deux voix de synthèse, plus régulières qu'une vraie personne : les vrais résultats seront moins bons.
PHRASES = ["Combien reste-t-il de places au parking du Port ?", "Ne fermez pas la barrière, une voiture est encore à l'intérieur.", "Je voudrais réserver deux places pour jeudi matin, à la Gare.",
           "Mon ticket est perdu, que dois-je faire ?", "La borne de paiement a débité ma carte deux fois.", "À quelle heure ferme le parking des Halles le dimanche ?",
           "Est-ce que le parking relais est gratuit avec un abonnement ?", "Mon numéro de dossier est le quatre cent douze."]
VOCABULAIRE = "Parkings du Port, de la Gare, des Halles et du Stade. Parking relais, barrière, borne, abonnement, ticket."


def dire(i):
    return voix.parler(PHRASES[i], *(("siwis",) if i % 2 else ("upmc", 1)))


def taux(sons, **reglages):
    faux = mots = 0
    debut, textes = time.monotonic(), []
    for i, son in enumerate(sons):
        texte, silence, langue = voix.transcrire(son, **reglages)
        e, n = erreurs(PHRASES[i], texte)
        faux, mots = faux + e, mots + n
        textes.append({"attendu": PHRASES[i], "texte": texte, "erreurs": e, "silence": round(silence, 3), "langue": langue})
    return {"taux": round(faux / mots, 3), "secondes": round((time.monotonic() - debut) / len(sons), 2), "textes": textes}


def bruits():
    r = []
    for sorte, decibels in ((None, None), ("souffle", 10), ("souffle", 0), ("brouhaha", 10), ("brouhaha", 5), ("brouhaha", 0)):
        sons = [dire(i) if sorte is None else voix.bruiter(dire(i), decibels, i, sorte) for i in range(len(PHRASES))]
        for taille in ("tiny", "base", "small"):
            r.append({"bruit": sorte or "aucun", "decibels": decibels, "taille": taille} | taux(sons, taille=taille))
            print(f"{sorte or 'aucun':9} {decibels if decibels is not None else '':>3}  {taille:6} {r[-1]['taux']:5.0%}   {r[-1]['secondes']:.2f} s", flush=True)
    return r


def reglages():
    r, sons = [], [voix.bruiter(dire(i), 5, i, "brouhaha") for i in range(len(PHRASES))]
    for nom, options in (("français annoncé", {}), ("langue devinée", {"langue": None}), ("anglais annoncé", {"langue": "en"}), ("avec vocabulaire", {"indice": VOCABULAIRE})):
        for taille in ("tiny", "base", "small"):
            r.append({"reglage": nom, "taille": taille} | taux(sons, taille=taille, **options))
            print(f"{nom:18} {taille:6} {r[-1]['taux']:5.0%}   {r[-1]['textes'][0]['texte'][:90]}", flush=True)
    return r


def silences():
    """Aucune parole dans ces sons. Tout mot écrit est inventé."""
    h, n, r = np.random.default_rng(1), voix.CADENCE * 5, []
    t = np.arange(n) / voix.CADENCE
    clic = np.zeros(n)
    clic[::8000] = 0.8
    sons = {"silence": np.zeros(n), "souffle léger": h.standard_normal(n) * 0.005, "souffle fort": h.standard_normal(n) * 0.1, "ronflement électrique": 0.1 * np.sin(2 * np.pi * 50 * t) + 0.05 * np.sin(2 * np.pi * 150 * t),
            "clics": clic, "sonnerie": 0.3 * np.sin(2 * np.pi * 880 * t) * (np.sin(2 * np.pi * 2 * t) > 0)}
    for nom, son in sons.items():
        son = son.astype(np.float32)
        presence = max(voix.presence(son))
        for taille in ("tiny", "base", "small"):
            texte, silence, _ = voix.transcrire(son, taille)
            r.append({"son": nom, "taille": taille, "texte": texte, "silence": round(silence, 3), "voix": round(presence, 3)})
            print(f"{nom:22} voix {presence:4.2f}  {taille:6} silence {silence:4.2f}  {texte[:90]!r}", flush=True)
    return r


if __name__ == "__main__":
    a = argparse.ArgumentParser()
    a.add_argument("quoi", choices=["bruits", "silences", "reglages"])
    a.add_argument("--json")
    o = a.parse_args()
    r = {"bruits": bruits, "silences": silences, "reglages": reglages}[o.quoi]()
    if o.json:
        pathlib.Path(o.json).write_text(json.dumps(r, ensure_ascii=False, indent=1), encoding="utf-8")
