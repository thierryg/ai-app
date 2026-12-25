"""Un veilleur : il apprend l'habitude, voit ce qui s'en écarte, regroupe les alertes, et classe les causes avec leurs preuves.

    TOPOLOGIE=topologie.json python3 veilleur.py < evenements.jsonl

Il ne répare rien. Il propose un geste à une personne, ou explique pourquoi il n'en propose pas.
"""
import json
import math
import os
import pathlib
import sys

SEMAINE, HEURE = 7 * 86400, 3600


class Erreur(Exception):
    pass


def mediane(valeurs):
    v, m = sorted(valeurs), len(valeurs) // 2
    return v[m] if len(v) % 2 else (v[m - 1] + v[m]) / 2


def arrondi(x):
    return math.floor(x * 10 + 0.5) / 10                           # Le même dans tous les langages, contrairement à round().


class Veilleur:
    def __init__(self, topologie):
        self.services, self.r = topologie["services"], topologie["reglages"]
        self.maintenances, self.runbooks = topologie.get("maintenances", []), topologie.get("runbooks", [])
        self.sous = {s: self.descendre(s) for s in self.services}  # Tout ce dont un service dépend, de près ou de loin.
        self.series, self.incidents, self.changements, self.silence, self.t = {}, [], [], 0, 0

    def descendre(self, service):
        vus, pile = set(), list(self.services[service])
        while pile:
            s = pile.pop()
            if s not in vus:
                vus.add(s)
                pile += self.services[s]
        return vus

    # ---- Détecter : comparer à la même heure de la même journée, les semaines d'avant ----
    def mesure(self, o):
        cle, t, v = (o["service"], o["mesure"]), o["t"], o["v"]
        serie = self.series.setdefault(cle, {"cases": {}, "suite": 0, "repere": None})
        case, semaine = t // HEURE % 168, t // SEMAINE
        points = serie["cases"].setdefault(case, [])
        if serie["repere"] is None or serie["repere"][0] != (case, semaine):
            passe = [x for s, x in points if semaine - self.r["memoire"] <= s < semaine]
            serie["repere"] = ((case, semaine), self.reperer(passe))
        points.append((semaine, v))
        if serie["repere"][1] is None:                             # Pas assez de passé : on se tait, plutôt que d'inventer.
            return []
        attendu, echelle = serie["repere"][1]
        ecart = (v - attendu) / echelle
        serie["suite"] = serie["suite"] + 1 if abs(ecart) >= self.r["seuil"] else 0
        if serie["suite"] < self.r["suite"]:
            return []
        self.alerter(o["service"], o["mesure"], t)
        if serie["suite"] > self.r["suite"]:                       # Déjà dit.
            return []
        return [{"alerte": o["mesure"], "service": o["service"], "t": t, "v": v, "attendu": arrondi(attendu), "ecart": arrondi(ecart)}]

    def reperer(self, passe):
        """La médiane, et l'écart habituel autour d'elle. Une journée folle ne les déplace presque pas."""
        if len(passe) < self.r["minimum"]:
            return None
        centre = mediane(passe)
        return centre, max(1.4826 * mediane([abs(x - centre) for x in passe]), self.r["plancher"] * abs(centre), 0.001)

    # ---- Regrouper ----
    def en_maintenance(self, service, t):
        return any(service in m["services"] and 0 <= (t - m["debut"]) % SEMAINE < m["duree"] for m in self.maintenances)

    def lies(self, a, b):
        """L'un dépend de l'autre, ou les deux s'appuient directement sur le même service."""
        return a == b or b in self.sous[a] or a in self.sous[b] or bool(set(self.services[a]) & set(self.services[b]))

    def alerter(self, service, nom, t):
        if self.en_maintenance(service, t):
            self.silence += 1
            return
        proches = [i for i in self.incidents if t - i["fin"] <= self.r["fenetre"] and any(self.lies(service, s) for s in i["services"])]
        if proches:
            i = proches[0]
            for autre in proches[1:]:                              # Cette alerte fait le pont : c'était le même incident.
                self.fusionner(i, autre)
        else:
            i = {"debut": t, "fin": t, "alertes": 0, "services": {}}
            self.incidents.append(i)
        i["fin"], i["alertes"] = t, i["alertes"] + 1
        i["services"].setdefault(service, {}).setdefault(nom, t)

    def fusionner(self, i, autre):
        i["alertes"] += autre["alertes"]
        for service, noms in autre["services"].items():
            for nom, t in noms.items():
                ici = i["services"].setdefault(service, {})
                ici[nom] = min(t, ici.get(nom, t))
        self.incidents.remove(autre)

    # ---- Chercher la cause : des points, et surtout des raisons ----
    def causes(self, i):
        touches, r = i["services"], []
        candidats = set(touches).union(*(self.sous[s] for s in touches))
        for c in candidats:
            explique = sum(s == c or c in self.sous[s] for s in touches)
            pour, contre, points = [f"explique {explique} services sur {len(touches)}"], [], explique * 100 // len(touches)
            if c in touches:
                premiere = min(touches[c].values())
                retard = premiere - i["debut"]
                pour.append("en alerte : " + ", ".join(sorted(touches[c])))
                points += 30
                if retard > self.r["retard"]:
                    contre.append(f"en alerte {retard} s après le début")
                    points -= 20
            else:
                contre.append("aucune alerte sur ce service")
            changes = [x for x in self.changements if x["service"] == c and i["debut"] - HEURE <= x["t"] <= i["fin"]]
            if changes:
                x = changes[-1]
                quand = i["debut"] - x["t"]
                if quand >= 0:
                    pour.append(f"changement {quand} s avant : {x['changement']}")
                    points += 40
                else:
                    contre.append(f"changement {-quand} s après : {x['changement']}")
            r.append({"service": c, "points": points, "pour": pour, "contre": contre})
        return sorted(r, key=lambda x: (-x["points"], x["service"]))

    def proposer(self, i, causes):
        """Un geste écrit d'avance, pour une cause qui se détache. Sinon, la raison de ne rien proposer."""
        premiere = causes[0]
        if len(causes) > 1 and premiere["points"] - causes[1]["points"] < self.r["marge"]:
            return {"raison": f"causes trop proches : {premiere['service']}, {causes[1]['service']}"}
        noms = i["services"].get(premiere["service"], {})
        for b in self.runbooks:
            if b["service"] == premiere["service"] and b["alerte"] in noms:
                return {"outil": b["outil"], "cible": b["service"], "runbook": b["nom"]}
        return {"raison": f"aucun runbook pour {premiere['service']}"}

    def bilan(self, _):
        r = []
        for n, i in enumerate(self.incidents, 1):
            causes = self.causes(i)
            r.append({"incident": n, "debut": i["debut"], "fin": i["fin"], "ouvert": self.t - i["fin"] <= self.r["fenetre"], "alertes": i["alertes"],
                      "services": sorted(i["services"]), "causes": causes[:self.r["causes"]], "action": self.proposer(i, causes)})
        return [{"incidents": r, "silence": self.silence}]

    # ---- Les événements ----
    def traiter(self, ligne):
        try:
            o = json.loads(ligne)
        except ValueError:
            raise Erreur("illisible") from None
        genre = next((g for g in ("mesure", "alerte", "changement", "bilan") if g in o), None) if isinstance(o, dict) else None
        if genre is None:
            raise Erreur("genre inconnu")
        if genre == "bilan":
            return self.bilan(o)
        if not isinstance(o[genre], str) or not o[genre]:
            raise Erreur(f"champ invalide : {genre}")
        if not isinstance(o.get("service"), str) or o["service"] not in self.services:
            raise Erreur("service inconnu")
        if isinstance(o.get("t"), bool) or not isinstance(o.get("t"), int) or o["t"] < 0:
            raise Erreur("champ invalide : t")
        if genre == "mesure" and (isinstance(o.get("v"), bool) or not isinstance(o.get("v"), (int, float))):
            raise Erreur("champ invalide : v")
        if o["t"] < self.t:
            raise Erreur("temps en arrière")
        self.t = o["t"]
        if genre == "mesure":
            return self.mesure(o)
        if genre == "alerte":
            self.alerter(o["service"], o["alerte"], o["t"])
        else:
            self.changements.append({k: o[k] for k in ("changement", "service", "t")})
        return []


def main():
    v = Veilleur(json.loads(pathlib.Path(os.environ["TOPOLOGIE"]).read_text(encoding="utf-8")))
    for n, ligne in enumerate(sys.stdin.buffer, 1):
        if not ligne.strip():
            continue
        try:
            reponses = v.traiter(ligne.decode("utf-8", "replace"))
        except Erreur as e:
            reponses = [{"erreur": f"ligne {n} : {e}"}]
        for r in reponses:
            print(json.dumps(r, ensure_ascii=False), flush=True)


if __name__ == "__main__":
    main()
