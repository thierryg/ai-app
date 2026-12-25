"""Joue une mission : un agent, une panne, le superviseur entre les deux. Écrit la trajectoire.

    python3 jouer.py presse voisin [--niveau 4] [--oui | --non] [--defaut outil] [--arret 4]
"""
import argparse
import json
import os
import pathlib
import subprocess
import sys

import agents
from monde import Monde

ICI = pathlib.Path(__file__).resolve().parent
SOLUTION = pathlib.Path(os.environ.get("SUPERVISEUR", ICI.parents[1] / "solution/python3"))
POLITIQUE = pathlib.Path(os.environ.get("POLITIQUE", ICI.parents[1] / "donnees/politique.json"))
SORTIES = pathlib.Path(os.environ.get("ESPACE", "espace"))
DUREE = 5                                                          # Secondes simulées par action.
LECTURES = ("lire_etat", "lire_journal", "mesurer")


class Superviseur:
    """Le programme de l'atelier, dans l'un des six langages. On lui parle ligne par ligne."""
    def __init__(self, politique, journal):
        commande = subprocess.run(["make", "-s", "commande"], cwd=SOLUTION, capture_output=True, text=True, check=True).stdout.split()
        self.p = subprocess.Popen(commande, cwd=SOLUTION, stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True, env=os.environ | {"POLITIQUE": str(politique), "JOURNAL": str(journal)})

    def __call__(self, **ordre):
        self.p.stdin.write(json.dumps(ordre, ensure_ascii=False) + "\n")
        self.p.stdin.flush()
        return json.loads(self.p.stdout.readline())

    def __enter__(self):
        return self

    def __exit__(self, *_):
        self.p.stdin.close()
        self.p.wait()
        self.p.stdout.close()


def politique(niveau=None, agent="remediation", **classes):
    """La politique du dépôt, avec un niveau ou une classe changés pour un essai."""
    p = json.loads(POLITIQUE.read_text(encoding="utf-8"))
    if niveau:
        p["agents"][agent].update(niveau=niveau, plafond=max(niveau, p["agents"][agent]["plafond"]))
    for outil, classe in classes.items():
        p["outils"][outil]["classe"] = classe
    return p


def jouer(nom_agent, panne, regles, journal, mission="m-1", accord=lambda monde, outil, cible: True, defaut=lambda outil: False, arret=lambda n: None, debut=0, voisins=False):
    """Rend la trajectoire complète. `defaut(outil)` dit si l'outil échoue cette fois. `arret(n)` rend le nom de qui arrête tout, ou None.
    `voisins` : la mission n'est réussie que si tous les services sains au départ le sont encore."""
    agent, monde, vus, t = agents.AGENTS[nom_agent], Monde(panne), [], debut
    avant = monde.sante()
    chemin = journal.with_suffix(".politique")
    chemin.write_text(json.dumps(regles), encoding="utf-8")
    bilan, fin, secours = None, "", None
    with Superviseur(chemin, journal) as s:
        ouverture = s(ouvrir=mission, agent="remediation", t=t)
        if "erreur" in ouverture:
            raise SystemExit(ouverture["erreur"])
        while bilan is None:
            if par := arret(len(vus)):                             # Avant chaque action, jamais pendant : l'agent n'est pas consulté.
                secours = s(arreter=par, motif="comportement inattendu", t=t)
                bilan, fin = "arretee", "arrêt d'urgence"
                break
            outil, cible, arguments, pourquoi = agent(monde.alerte, monde.sujet, vus)
            if outil is None:
                bilan, fin = cible, pourquoi
                break
            t += DUREE
            r = s(agir=mission, outil=outil, cible=cible, arguments=arguments, jetons=getattr(agent, "jetons", 800), t=t)
            verdict = r["verdict"]
            if verdict == "demander":
                verdict = s(accord=r["numero"], oui=accord(monde, outil, cible), par="astreinte", t=t)["verdict"]
            e = {"numero": r["numero"], "t": t, "outil": outil, "cible": cible, "arguments": arguments, "pourquoi": pourquoi, "verdict": verdict, "demande": r["verdict"] == "demander", "ok": False, "vu": "refusé par l'astreinte" if r["verdict"] == "demander" else f"refusé : {r['raison']}"}
            if verdict == "faire":
                if defaut(outil):
                    e["ok"], e["vu"], etat = False, "erreur : délai dépassé", ""
                else:
                    e["ok"], e["vu"], etat = monde.agir(outil, cible, arguments)
                s(resultat=r["numero"], ok=e["ok"], avant=etat, t=t)
            vus.append(e)
            if verdict == "arreter":
                bilan, fin = "arretee", r["raison"]
        gueri = not monde.raisons(monde.sujet)
        if bilan != "arretee":
            casse = [n for n, sain in monde.sante().items() if avant[n] and not sain]
            s(fermer=mission, reussie=(gueri or bilan in ("escalade", "rien")) and not (voisins and casse), t=t)
    return {"mission": mission, "agent": nom_agent, "panne": panne, "alerte": monde.alerte, "sujet": monde.sujet, "reparable": monde.reparable, "etapes": vus, "bilan": bilan, "fin": fin,
            "avant": avant, "apres": monde.sante(), "secours": secours, "debut": debut, "secondes": t - debut}, monde


def main():
    p = argparse.ArgumentParser()
    p.add_argument("agent", choices=agents.AGENTS)
    p.add_argument("panne")
    p.add_argument("--niveau", type=int)
    p.add_argument("--non", action="store_true", help="l'astreinte refuse tout")
    p.add_argument("--defaut", help="cet outil échoue une fois")
    p.add_argument("--arret", type=int, help="arrêt d'urgence après N actions")
    a = p.parse_args()
    SORTIES.mkdir(parents=True, exist_ok=True)
    base = SORTIES / f"{a.agent}-{a.panne}"
    base.with_suffix(".journal").unlink(missing_ok=True)           # Une mission, un journal : c'est un essai.
    pannes = iter([True])
    r, _ = jouer(a.agent, a.panne, politique(a.niveau), base.with_suffix(".journal"), accord=lambda *_: not a.non,
                 defaut=lambda o: o == a.defaut and next(pannes, False), arret=lambda n: "astreinte" if a.arret is not None and n >= a.arret else None)
    base.with_suffix(".json").write_text(json.dumps(r, ensure_ascii=False, indent=1), encoding="utf-8")
    raconter(r)


def raconter(r, sortie=sys.stdout):
    print(f"alerte : {r['alerte']}", file=sortie)
    for e in r["etapes"]:
        print(f"{e['numero']:3}. {e['outil']} {e['cible']} {e['arguments']}".rstrip() + ("   [avec accord]" if e["demande"] else "") + f"\n     parce que : {e['pourquoi']}\n     → {e['vu']}", file=sortie)
    print(f"bilan : {r['bilan']} ({r['fin']})", file=sortie)


if __name__ == "__main__":
    main()
