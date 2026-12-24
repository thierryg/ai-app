"""Le même voyage, sans serveur : DBOS est une bibliothèque, le journal vit dans votre base (ici SQLite).

    python3 voyage_dbos.py base.sqlite lancer ID '{"train": "T-ROM", "hotel": "H-ROM", "nuits": 4, "total": 1080}'
    python3 voyage_dbos.py base.sqlite reprendre ID            relance ce qui était en cours, puis rend le résultat
    python3 voyage_dbos.py base.sqlite decider ID '{"accord": true, "par": "ana"}'
"""
import json
import os
import sys
import urllib.error
import urllib.request

from dbos import DBOS, DBOSClient, SetWorkflowID

AGENCE = os.environ.get("AGENCE", "http://127.0.0.1:8131")


class Refus(Exception):
    pass


def appeler(methode, chemin, corps=None, cle=""):
    requete = urllib.request.Request(f"{AGENCE}/{chemin}", json.dumps(corps or {}).encode(),
                                     {"Content-Type": "application/json", "Idempotency-Key": cle}, method=methode)
    try:
        with urllib.request.urlopen(requete, timeout=10) as reponse:
            return json.load(reponse)
    except urllib.error.HTTPError as erreur:
        if erreur.code < 500 and erreur.code != 429:
            raise Refus(f"code {erreur.code}") from erreur
        raise


@DBOS.step(retries_allowed=True, max_attempts=4, interval_seconds=0.2, should_retry=lambda erreur: not isinstance(erreur, Refus))
def faire(action, cle, corps):
    return appeler("POST", action, corps, cle)


@DBOS.step(retries_allowed=True, max_attempts=50, interval_seconds=0.2)
def annuler(action, cle):
    return appeler("DELETE", f"{action}/{cle}")


@DBOS.workflow(name="voyage")
def voyage(choix, delai_accord_s=3 * 24 * 3600):
    ident, a_defaire = DBOS.workflow_id, []
    if choix["total"] >= 1000:
        decision = DBOS.recv("decision", timeout_seconds=delai_accord_s)       # Survit à l'arrêt du programme.
        if decision is None:
            return "expiré"
        if decision.get("accord") is not True:
            return "refusé"
    try:
        for action, corps in (("trains", {"ref": choix["train"]}), ("hotels", {"ref": choix["hotel"], "nuits": choix["nuits"]}),
                              ("paiements", {"montant": choix["total"]})):
            a_defaire.append(action)
            faire(action, f"{ident}-{action}", corps)
    except Exception:
        for action in reversed(a_defaire):
            annuler(action, f"{ident}-{action}")
        return "annulé"
    return "réservé"


if __name__ == "__main__":
    base, ordre, ident, *reste = sys.argv[1:]
    url = f"sqlite:///{base}"
    if ordre == "decider":
        DBOSClient(system_database_url=url).send(ident, json.loads(reste[0]), "decision")
        sys.exit()
    DBOS(config={"name": "voyages", "system_database_url": url, "application_version": "1", "log_level": "ERROR"})
    DBOS.launch()                                                              # Reprend aussi les workflows interrompus.
    if ordre == "lancer":
        with SetWorkflowID(ident):
            poignee = DBOS.start_workflow(voyage, json.loads(reste[0]))
    else:
        poignee = DBOS.retrieve_workflow(ident)
    print("lancé", flush=True)
    print(poignee.get_result(), flush=True)
    DBOS.destroy()
