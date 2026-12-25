"""Une nuit entière : la panne tombe, le veilleur voit, regroupe, explique, propose. Une personne accepte. Le runbook répare, ou appelle.

    python3 nuit.py connexions
    python3 nuit.py connexions --refuser
"""
import argparse
import json
import pathlib

import parc
from evaluer import TOPOLOGIE, Veilleur
from runbook import Monde, executer

SORTIES = pathlib.Path("/tmp/espace-30")
DEBUT = 4 * parc.SEMAINE + 3 * parc.JOUR + 3 * 3600 + 600          # Jeudi, 3 h 10.


def heure(t):
    return f"{t % parc.JOUR // 3600:02} h {t % 3600 // 60:02}"


def instruire():
    v = Veilleur(TOPOLOGIE)
    for f in parc.mesures(0, 4 * parc.SEMAINE + 3 * parc.JOUR):
        v.traiter(json.dumps(f))
    return v


def nuit(panne, accord, v, graine=30, debut=DEBUT, dire=print):
    """Rend la chronologie : quoi, et quand."""
    monde, histoire = Monde(panne, debut, graine), {"panne": debut}
    monde.t = debut - debut % parc.JOUR                            # La nuit commence à minuit, sans rien de spécial.
    coupable, _, change = parc.PANNES[panne]
    changes = [parc.changement(change, coupable, debut - 240)] if change else []
    precedente, deja, issue = None, None, None
    while monde.t < debut + 4 * 3600:
        monde.avancer(v, changes)
        ouverts = [i for i in v.incidents if i["debut"] >= debut and v.t - i["fin"] <= v.r["fenetre"]]
        if ouverts and "vue" not in histoire:
            histoire["vue"] = v.t
            dire(f"{heure(v.t)}  incident ouvert : {', '.join(sorted(ouverts[0]['services']))}")
        if ouverts and issue in (None, "appel"):                   # On a appelé quelqu'un ? On continue quand même à regarder.
            causes = v.causes(ouverts[0])
            premiere = causes[0]
            if precedente == premiere["service"] and (action := v.proposer(ouverts[0], causes)) != deja:                  # Deux relevés de suite, la même cause : elle est assez stable pour en parler.
                deja = action
                histoire["comprise"], histoire["cause"], histoire["contre"] = v.t, premiere["service"], premiere["contre"]
                dire(f"{heure(v.t)}  cause probable : {premiere['service']}, {premiere['points']} points")
                dire("".join(f"           + {p}\n" for p in premiere["pour"]) + "".join(f"           - {c}\n" for c in premiere["contre"]) + f"           écartée : {causes[1]['service']}, {causes[1]['points']} points")
                if "raison" in action:
                    issue = "appel"
                    dire(f"{heure(v.t)}  aucun geste proposé : {action['raison']}. On appelle l'astreinte.")
                else:
                    dire(f"{heure(v.t)}  proposé : {action['runbook']}")
                    issue = executer(action["runbook"], v, monde, accord, dire)
                    histoire["geste"] = v.t
            precedente = premiere["service"]
        if "vue" in histoire and not ouverts:
            break
    histoire |= {"retabli": max((i["fin"] for i in v.incidents if i["debut"] >= debut), default=None), "issue": issue}
    return histoire


def main():
    p = argparse.ArgumentParser()
    p.add_argument("panne", choices=parc.PANNES)
    p.add_argument("--refuser", action="store_true")
    a = p.parse_args()
    h = nuit(a.panne, lambda nom, geste: not a.refuser, instruire())
    minutes = lambda quoi: f"{(h[quoi] - h['panne']) / 60:.0f} min" if h.get(quoi) else "jamais"
    print(f"\nvue en {minutes('vue')}, comprise en {minutes('comprise')}, rétablie en {minutes('retabli')} ({h['issue']})")
    SORTIES.mkdir(parents=True, exist_ok=True)
    (SORTIES / f"{a.panne}.json").write_text(json.dumps(h, ensure_ascii=False), encoding="utf-8")


if __name__ == "__main__":
    main()
