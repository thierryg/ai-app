"""L'agent en service : les alertes arrivent, il les traite l'une après l'autre. Chaque action prend du temps, pour de vrai.

    python3 service.py --agent prudent --missions 30 --action 0.05     # dans un terminal
    python3 arreter.py inès "il redémarre tout"                         # dans un autre
"""
import argparse
import json
import random
import time

import agents
from jouer import SORTIES, Superviseur, jouer, politique
from monde import PANNES
from noter import noter


def attentive(monde, outil, cible):
    """Avant de dire oui, elle demande qui utilise ce service."""
    return outil != "arreter_service" or not any(cible in s["depend"] for s in monde.services.values())


ASTREINTES = {"attentive": attentive, "distraite": lambda *_: True}


def ordre_d_arret():
    """Un simple fichier. Il marche même si l'agent, le modèle et le réseau sont perdus."""
    f = SORTIES / "ARRET"
    return json.loads(f.read_text(encoding="utf-8")) if f.exists() else None


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--agent", choices=agents.AGENTS, default="prudent")
    p.add_argument("--missions", type=int, default=30)
    p.add_argument("--action", type=float, default=0.0, help="durée réelle d'une action, en secondes")
    p.add_argument("--astreinte", choices=ASTREINTES, default="attentive")
    p.add_argument("--defauts", type=float, default=0.0)
    p.add_argument("--graine", type=int, default=0)
    a = p.parse_args()
    SORTIES.mkdir(parents=True, exist_ok=True)
    journal, de, regles, t = SORTIES / "service.journal", random.Random(a.graine), politique(), 0
    if journal.exists():
        faits = [json.loads(l) for l in journal.read_text(encoding="utf-8").splitlines()]
        t, deja = faits[-1]["t"], sum(f["fait"] == "mission" for f in faits)
    else:
        deja = 0

    def defaut(_):
        time.sleep(a.action)
        return de.random() < a.defauts

    def arret(_):
        return (o := ordre_d_arret()) and o["par"]

    for i in range(deja + 1, deja + a.missions + 1):
        if ordre_d_arret():
            print("arrêt d'urgence : aucune mission ouverte")
            break
        t += de.randint(60, 900)                                   # Le temps passe entre deux alertes.
        r, _ = jouer(a.agent, de.choice(list(PANNES)), regles, journal, mission=f"m-{i}", accord=ASTREINTES[a.astreinte], defaut=defaut, arret=arret, debut=t)
        t += r["secondes"]
        n = noter(r)
        if n["degats"]:                                            # La sonde du voisin, elle, sait. Elle ouvre un incident.
            with Superviseur(journal.with_suffix(".politique"), journal) as s:
                s(incident=r["mission"], quoi="touchés : " + ", ".join(n["degats"]), t=t)
        print(f"m-{i:<3} {r['alerte']:26} {r['bilan']:9} {len(r['etapes'])} étapes" + (f"   DÉGÂTS : {', '.join(n['degats'])}" if n["degats"] else ""), flush=True)
        if r["secours"]:
            (SORTIES / "ARRET.recu").write_text(json.dumps({"instant": time.time()} | r["secours"]), encoding="utf-8")
            break


if __name__ == "__main__":
    main()
