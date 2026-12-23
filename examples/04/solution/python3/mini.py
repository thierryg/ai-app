"""Les trois briques d'un modèle de langage : tokeniseur BPE, tête d'attention et échantillonneur."""
import json
import math
import sys
from collections import Counter


def fusionner(ids, paire, nouveau):
    sortie, i = [], 0
    while i < len(ids):
        if i + 1 < len(ids) and (ids[i], ids[i + 1]) == paire:
            sortie.append(nouveau)
            i += 2
        else:
            sortie.append(ids[i])
            i += 1
    return sortie


def entrainer(texte, nombre):
    ids, fusions = list(texte.encode()), []
    for nouveau in range(256, 256 + nombre):
        paires = Counter(zip(ids, ids[1:]))
        if not paires:
            break
        paire, vues = min(paires.items(), key=lambda p: (-p[1], p[0]))  # La plus fréquente, puis la plus petite.
        if vues < 2:
            break
        ids = fusionner(ids, paire, nouveau)
        fusions.append(list(paire))
    return fusions


def encoder(texte, fusions):
    ids = list(texte.encode())
    for rang, paire in enumerate(fusions):              # Dans l'ordre de l'apprentissage.
        ids = fusionner(ids, tuple(paire), 256 + rang)
    return ids


def decoder(jetons, fusions):
    octets = [[i] for i in range(256)]
    for a, b in fusions:
        octets.append(octets[a] + octets[b])
    return [o for jeton in jetons for o in octets[jeton]]


def softmax(scores):
    haut = max(scores)                                  # Sans cette soustraction, exp(1000) déborde.
    exposants = [math.exp(s - haut) for s in scores]
    return [e / sum(exposants) for e in exposants]


def attention(q, k, v, masque):
    poids = []
    for i, requete in enumerate(q):
        scores = [sum(a * b for a, b in zip(requete, cle, strict=True)) / math.sqrt(len(cle)) for cle in k]
        poids.append(softmax([-math.inf if masque and j > i else s for j, s in enumerate(scores)]))
    sortie = [[sum(p * ligne[c] for p, ligne in zip(rang, v, strict=True)) for c in range(len(v[0]))] for rang in poids]
    return poids, sortie


def distribution(scores, temperature, top_k, top_p):
    ordre = sorted(range(len(scores)), key=lambda i: (-scores[i], i))
    if temperature == 0:
        ordre, temperature = ordre[:1], 1.0             # Choix glouton : diviser par zéro n'a pas de sens.
    if top_k:
        ordre = ordre[:top_k]
    p = softmax([scores[i] / temperature for i in ordre])
    garde, total = 0, 0.0
    while garde < len(p) and total < top_p:             # Le plus petit groupe qui atteint top_p.
        total += p[garde]
        garde += 1
    resultat = [0.0] * len(scores)
    for i, x in zip(ordre[:garde], p):
        resultat[i] = x / total
    return resultat


def tirer(probabilites, hasard):
    total = 0.0
    for i, p in enumerate(probabilites):
        total += p
        if hasard < total:
            return i
    return max(i for i, p in enumerate(probabilites) if p > 0)     # Les arrondis peuvent laisser un total de 0,9999.


def traiter(d):
    match d["commande"]:
        case "entrainer":
            return {"fusions": entrainer(d["texte"], d["nombre"])}
        case "encoder":
            return {"jetons": encoder(d["texte"], d["fusions"])}
        case "decoder":
            return {"octets": decoder(d["jetons"], d["fusions"])}
        case "attention":
            poids, sortie = attention(d["q"], d["k"], d["v"], d["masque"])
            return {"poids": poids, "sortie": sortie}
        case "distribution":
            return {"probabilites": distribution(d["scores"], d["temperature"], d["top_k"], d["top_p"])}
        case "tirer":
            return {"jeton": tirer(d["probabilites"], d["hasard"])}
    raise ValueError("commande inconnue")


if __name__ == "__main__":
    try:
        print(json.dumps(traiter(json.load(sys.stdin))))
    except (ValueError, KeyError, TypeError, IndexError) as erreur:
        sys.exit(f"entrée invalide : {type(erreur).__name__} {erreur}")
