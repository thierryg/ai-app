"""5. Superviser. Trois questions, de la plus rapide à la plus sûre :
   le contrat est-il tenu ? les entrées ont-elles bougé ? le modèle a-t-il encore raison ?

    python3 surveiller.py --jour 321 [--monde sans_purge] [--html]

Code de sortie : 0 rien à faire, 1 quelqu'un doit regarder.
"""
import argparse
import json
import os
import subprocess
import sys

from commun import PARAMETRES, SORTIES, bilan, ecrire_json, exemples, lire_exemples
from parc import MONDES, parc
from prevoir import FENETRE, HORIZON, NOMS

p, s = PARAMETRES["donnees"], PARAMETRES["surveillance"]


def demandes(lignes, debut, fin):
    """Ce que les agents ont envoyé au service, chaque jour, pour chaque disque."""
    disques = {}
    for jour, disque, role, capacite, utilise, ecrit in lignes:
        d = disques.setdefault(disque, {"role": role, "capacite": capacite, "mesures": []})
        d["mesures"].append({"jour": jour, "utilise_pct": utilise, "ecrit_gio": ecrit})
        if debut <= jour < fin and len(d["mesures"]) >= FENETRE:
            yield jour, {"disque": disque, "role": role, "capacite_gio": capacite, "mesures": d["mesures"][-FENETRE:]}


def interroger(envoi, modele="service/prod/modele.json"):
    r = subprocess.run([sys.executable, "prevoir.py"], input="".join(json.dumps(d) + "\n" for _, d in envoi), capture_output=True, text=True,
                       env={**os.environ, "MODELE": modele}, check=True)
    lignes = [json.loads(x) for x in r.stdout.splitlines()]
    return lignes[:-1], lignes[-1]["bilan"]


def surveiller(monde, jour):
    # Le monde « réel » : ce que l'agent envoie, et ce qui arrive vraiment aux disques.
    envoye = parc(jour, p["disques"], p["graine"], monde, p["bascule"])
    vrai = envoye if monde != "fraction" else parc(jour, p["disques"], p["graine"], "normal", p["bascule"])
    _, frais = interroger(list(demandes(envoye, jour - s["jours"], jour)))
    # Les étiquettes ont sept jours de retard : on juge les prévisions d'avant.
    fin = jour - HORIZON
    anciennes = list(demandes(envoye, fin - s["jours"], fin))
    reponses, _ = interroger(anciennes)
    verite = {(x[0], x[1]): (x[2], x[-1]) for x in exemples(vrai)}
    juges = [(*verite[j, d["disque"]], bool(r.get("alerte"))) for (j, d), r in zip(anciennes, reponses)]
    couts = PARAMETRES["couts"]
    roles = {q: bilan([y for r, y, _ in juges if r == q], [a for r, _, a in juges if r == q], couts) for q in sorted({r for r, _, _ in juges})}
    total = bilan([y for _, y, _ in juges], [a for _, _, a in juges], couts)
    oublies = [r for r, b in roles.items() if b["saturations"] >= 10 and b["rappel"] < s["rappel_role"]]
    if frais["etat"] == "contrat":
        decision = "réparer la mesure"
    elif oublies:
        decision = "réentraîner"
    elif frais["etat"] == "derive":
        decision = "enquêter"
    else:
        decision = "rien"
    return {"jour": jour, "monde": monde, "version": frais["version"], "service": frais, "performance": total, "roles": roles, "roles_oublies": oublies, "decision": decision}


def rapport(monde, jour):
    """Le même constat avec Evidently : une page à ouvrir dans un navigateur."""
    import pandas as pd
    from evidently import Report
    from evidently.presets import DataDriftPreset
    _, _, reference, _ = lire_exemples(SORTIES / "entrainement.csv")
    lignes = [x for x in exemples(parc(jour + HORIZON, p["disques"], p["graine"], monde, p["bascule"])) if jour - s["jours"] <= x[0] < jour]
    noms = list(NOMS[:6])
    r = Report([DataDriftPreset()]).run(pd.DataFrame([x[3:9] for x in lignes], columns=noms), pd.DataFrame([x[:6] for x in reference], columns=noms))
    r.save_html(str(SORTIES / "derive.html"))
    for m in r.dict()["metrics"]:
        print(f"   {m['metric_name'][:90]:92} {m['value']}")


if __name__ == "__main__":
    a = argparse.ArgumentParser()
    a.add_argument("--jour", type=int, required=True)
    a.add_argument("--monde", choices=MONDES, default=p["monde"])
    a.add_argument("--html", action="store_true")
    o = a.parse_args()
    r = surveiller(o.monde, o.jour)
    ecrire_json(SORTIES / "surveillance.json", r)
    b = r["service"]
    print(f"jour {o.jour}, modèle {r['version']}")
    print(f"1. contrat     {b['acceptees']} acceptées sur {b['lues']}, refus {b['refus'] or 'aucun'}")
    print(f"2. entrées     PSI le plus haut {max(b['psi'].values(), default=0):.3f} ({max(b['psi'], key=b['psi'].get, default='-')}), alerte à 0.25")
    print(f"3. résultats   rappel {r['performance']['rappel']:.2f}, précision {r['performance']['precision']:.2f}   "
          + ", ".join(f"{q} {x['rappel']:.2f} ({x['saturations']})" for q, x in r["roles"].items()))
    print(f"décision : {r['decision']}")
    if o.html:
        rapport(o.monde, o.jour)
    sys.exit(r["decision"] != "rien")
