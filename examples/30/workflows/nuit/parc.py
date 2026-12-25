"""Onze services, vingt-cinq mesures, une toutes les cinq minutes. Même graine, mêmes nombres.

    python3 parc.py --panne connexions > nuit.jsonl         # quatre semaines calmes, puis une semaine avec la panne

Le temps commence un lundi à 0 h UTC. Le parc a ses habitudes : le jour, la nuit, le dimanche, et une sauvegarde le dimanche à 3 h.
"""
import argparse
import json
import math
import pathlib
import random

PAS, JOUR, SEMAINE = 300, 86400, 7 * 86400
DONNEES = pathlib.Path(__file__).resolve().parents[2] / "donnees"
SERVICES = json.loads((DONNEES / "topologie.json").read_text(encoding="utf-8"))["services"]
LATENCES = {"boutique": 180, "api": 60, "recherche": 90, "paiement": 120, "facturation": 200, "rapports": 900, "base": 12, "file": 5, "cache": 2, "entrepot": 400, "stockage": 4}
SAUVEGARDE = 6 * JOUR + 3 * 3600

# Panne : service, effet sur ses propres mesures, changement qui la précède (ou None).
PANNES = {
    "connexions": ("base", {"connexions": 4.0, "latence": 7.0}, "limite de connexions : 200 → 20"),
    "disque": ("stockage", {"disque": 1.9, "latence": 9.0}, None),
    "file": ("file", {"attente": 25.0, "latence": 6.0}, None),
    "cache": ("cache", {"erreurs": 60.0}, "cache redémarré"),
    "version": ("api", {"latence": 4.0, "erreurs": 40.0}, "api 5.12 déployée"),
    "requete": ("recherche", {"latence": 8.0}, "nouvel index de recherche"),
    "muet": ("entrepot", {}, None),                                # Il est en panne, et ne le dit pas.
    "migration": ("entrepot", {}, "entrepôt migré"),               # Pareil, mais quelqu'un y a touché.
}


def charge(t):
    """L'activité, de 0 à 1 : un creux la nuit, deux bosses le jour, un dimanche calme."""
    h, jour = t % JOUR / 3600, t // JOUR % 7
    return (0.08 + 0.75 * math.exp(-((h - 11) / 2.6) ** 2) + 0.65 * math.exp(-((h - 17.5) / 2.4) ** 2)) * (1, 1, 1, 1, 1.1, 0.7, 0.45)[jour]


def dependants(service):
    """Qui souffre, et à quelle distance."""
    distances, file = {service: 0}, [service]
    while file:
        s = file.pop(0)
        for autre, besoins in SERVICES.items():
            if s in besoins and autre not in distances:
                distances[autre] = distances[s] + 1
                file.append(autre)
    return distances


def mesures(debut, fin, graine=30, pannes=(), sauvegarde=SAUVEGARDE, trafic=lambda t: 1.0):
    """Les événements de [debut, fin[. `pannes` : liste de (nom, début, fin)."""
    effets = []
    for nom, de, a in pannes:
        service, propres, _ = PANNES[nom]
        hasard = random.Random(f"{graine}-{nom}")                 # La cause ne crie pas toujours la première : chaque service est relevé à son rythme.
        distances = dependants(service)
        effets.append((de, a, service, propres, distances, {s: hasard.randrange(4) * PAS for s in distances}))
    for t in range(debut, fin, PAS):
        c, copie = charge(t) * trafic(t), 0 <= t % SEMAINE - sauvegarde < 3600
        for s in SERVICES:
            de = random.Random(f"{graine}-{s}-{t}")
            v = {"latence": LATENCES[s] * (1 + 0.6 * c) * de.lognormvariate(0, 0.06), "erreurs": 0.2 * de.lognormvariate(0, 0.25)}
            if s == "base":
                v["connexions"] = (30 + 120 * c) * de.lognormvariate(0, 0.05)
            if s == "stockage":
                v["disque"] = 45 + 6 * (t % JOUR / JOUR) + de.gauss(0, 0.4)      # Il se remplit le jour, une purge passe à minuit.
            if s == "file":
                v["attente"] = (4 + 20 * c) * de.lognormvariate(0, 0.12)
            if copie and s in ("base", "stockage", "recherche", "facturation", "paiement", "api", "boutique"):
                v["latence"] *= {"base": 5, "stockage": 8}.get(s, 2.5)
            for commence, cesse, source, propres, distances, retards in effets:
                if s in distances and commence + retards[s] <= t < cesse + retards[s]:
                    if s == source:
                        for m, k in propres.items():
                            v[m] *= k
                    else:                                          # Plus on est loin de la source, moins on souffre.
                        v["latence"] *= 1 + 4 / distances[s]
                        v["erreurs"] *= 1 + 12 / distances[s]
            for m, x in v.items():
                yield {"mesure": m, "service": s, "t": t, "v": round(x, 2)}


def changement(quoi, service, t):
    return {"changement": quoi, "service": service, "t": t}


def scenario(panne=None, debut=4 * SEMAINE + 3 * JOUR + 14 * 3600, duree=5400, graine=30, leurres=True, **options):
    """Une semaine : la panne, le changement qui la cause, et deux changements qui n'y sont pour rien."""
    pannes = [(panne, debut, debut + duree)] if panne else []
    faits = list(mesures(4 * SEMAINE, 5 * SEMAINE, graine, pannes, **options))
    if panne and PANNES[panne][2]:
        faits.append(changement(PANNES[panne][2], PANNES[panne][0], debut - 240))
    if leurres:
        de = random.Random(f"leurre-{graine}-{panne}")
        for texte, ecart in (("mise à jour de routine", -1500), ("nouvelle bannière", 660)):
            faits.append(changement(texte, de.choice([s for s in SERVICES if not panne or s != PANNES[panne][0]]), debut + ecart))
    return sorted(faits, key=lambda f: f["t"])


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--panne", choices=PANNES)
    p.add_argument("--graine", type=int, default=30)
    a = p.parse_args()
    for f in (*mesures(0, 4 * SEMAINE, a.graine), *scenario(a.panne, graine=a.graine), {"bilan": True}):
        print(json.dumps(f, ensure_ascii=False))
