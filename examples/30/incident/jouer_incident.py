"""Dimanche 25 octobre 2026. L'astreinte est réveillée par sept services à la fois. Rien n'est en panne.

    python3 jouer_incident.py                                      # la nuit telle qu'elle s'est passée
    python3 jouer_incident.py --fenetre                            # première correction : la fenêtre suit l'heure de Paris
    python3 jouer_incident.py --corrige                            # la deuxième, qui suffit
"""
import datetime as dt
import json
import pathlib
import sys
import zoneinfo

ICI = pathlib.Path(__file__).resolve().parent
sys.path[:0] = [str(ICI.parent / "workflows/nuit"), str(ICI.parent / "solution/python3")]
import parc  # noqa: E402
from veilleur import Veilleur  # noqa: E402

PARIS, UTC = zoneinfo.ZoneInfo("Europe/Paris"), dt.UTC
ORIGINE = dt.datetime(2026, 9, 21, tzinfo=UTC)                     # t = 0 : un lundi, à 0 h UTC.
SEMAINES = 4


def sauvegarde(semaine):
    """La sauvegarde part le dimanche à 4 h, à l'heure de Paris. En secondes depuis ORIGINE."""
    jour = ORIGINE.date() + dt.timedelta(days=7 * semaine + 6)
    return int((dt.datetime.combine(jour, dt.time(4), PARIS) - ORIGINE).total_seconds())


def nuit(corrige=""):
    """Quatre semaines d'habitudes, puis la nuit du dimanche. Rend (bilan, alertes de la nuit)."""
    topologie = json.loads((parc.DONNEES / "topologie.json").read_text(encoding="utf-8"))
    fenetre = topologie["maintenances"][0]
    # Écrit en septembre : « la sauvegarde est à 2 h UTC ». C'était vrai en septembre.
    fenetre["debut"] = sauvegarde(SEMAINES if corrige else 0) % parc.SEMAINE
    if corrige == "corrige":                                       # L'habitude, elle, attend encore la sauvegarde à l'ancienne heure. Pendant quatre semaines.
        topologie["maintenances"].append(fenetre | {"nom": "ancienne heure", "debut": sauvegarde(0) % parc.SEMAINE})
    v, alertes = Veilleur(topologie), []
    dimanche = SEMAINES * parc.SEMAINE + 6 * parc.JOUR
    morceaux = [(s * parc.SEMAINE, (s + 1) * parc.SEMAINE, s) for s in range(SEMAINES)] + [(dimanche, dimanche + 6 * 3600, SEMAINES)]
    for debut, fin, semaine in morceaux:
        for f in parc.mesures(debut, fin, sauvegarde=sauvegarde(semaine) % parc.SEMAINE):
            r = v.traiter(json.dumps(f))
            alertes += r if debut == dimanche else []
        if debut < dimanche:
            v.silence, v.incidents = 0, []                         # On ne compte que la nuit de l'incident.
    return v.traiter('{"bilan": true}')[0], alertes


def heure(t, zone):
    return (ORIGINE + dt.timedelta(seconds=t)).astimezone(zone).strftime("%H h %M")


def main():
    bilan, alertes = nuit(sys.argv[1].strip("-") if len(sys.argv) > 1 else "")
    print("UTC       signal                    mesuré   attendu    écart")
    for a in alertes:
        print(f"{heure(a['t'], UTC)}   {a['service'] + ' ' + a['alerte']:22} {a['v']:9.1f} {a['attendu']:9.1f} {a['ecart']:+8.1f}")
    print(f"\nalertes tues par la fenêtre de maintenance : {bilan['silence']}")
    for i in bilan["incidents"]:
        print(f"incident de {heure(i['debut'], UTC)} à {heure(i['fin'], UTC)} : {i['alertes']} alertes, {len(i['services'])} services")
        print(f"  cause probable : {i['causes'][0]['service']}, {i['causes'][0]['points']} points")
        print(f"  action : {i['action']}")
    print("astreinte réveillée" if bilan["incidents"] else "l'astreinte dort")


if __name__ == "__main__":
    main()
