"""Un petit opérateur GitOps : lire ce que l'on veut, regarder ce qui est, réduire l'écart. Puis recommencer."""
import hashlib
import json
import os
import pathlib
import re
import signal
import sys
import threading
import urllib.error
import urllib.parse
import urllib.request

ETIQUETTE, EMPREINTE, GARDER = "cursus/application", "cursus/empreinte", "cursus/garder"
SORTES = {"ConfigMap": ("v1", "/api/v1", "configmaps"), "Service": ("v1", "/api/v1", "services"),
          "Deployment": ("apps/v1", "/apis/apps/v1", "deployments")}            # Dans l'ordre où on les applique.
NOM = re.compile(r"[a-z0-9]([a-z0-9-]{0,61}[a-z0-9])?")
CODES = {"synchro": 0, "ecart": 1, "erreur": 1, "invalide": 2, "injoignable": 3}


class Invalide(Exception):
    pass


class Refus(Exception):
    """Le cluster a répondu, et il a dit non."""


class Cluster:
    def __init__(self, base, espace):
        self.base, self.espace = base.rstrip("/"), espace

    def appeler(self, methode, sorte, nom="", question="", corps=None, genre="application/json"):
        _, groupe, pluriel = SORTES[sorte]
        url = f"{self.base}{groupe}/namespaces/{self.espace}/{pluriel}{'/' + nom if nom else ''}{question}"
        donnees = None if corps is None else json.dumps(corps).encode()
        requete = urllib.request.Request(url, donnees, {"Content-Type": genre}, method=methode)
        try:
            with urllib.request.urlopen(requete, timeout=10) as r:
                return json.load(r)
        except urllib.error.HTTPError as e:
            if e.code == 404 and methode != "PATCH":             # Rien à lire, ou déjà supprimé : c'est une réponse. Pour une
                return None                                      # écriture, c'est l'espace qui manque : c'est un refus.
            raise Refus(e.code) from None

    def lire(self, sorte, nom):
        return self.appeler("GET", sorte, nom)

    def les_notres(self, sorte, application):
        selecteur = urllib.parse.quote(f"{ETIQUETTE}={application}", safe="")
        return (self.appeler("GET", sorte, question=f"?labelSelector={selecteur}") or {}).get("items") or []

    def appliquer(self, objet):
        """« Server-side apply » : le serveur retient quels champs sont à nous, et retire ceux que nous ne demandons plus."""
        return self.appeler("PATCH", objet["kind"], objet["metadata"]["name"], "?fieldManager=cursus&force=true", objet, "application/apply-patch+yaml")

    def supprimer(self, sorte, objet):
        """Seulement CET objet : s'il a été recréé entre-temps sous le même nom, son uid a changé."""
        self.appeler("DELETE", sorte, objet["metadata"]["name"], corps={"kind": "DeleteOptions", "apiVersion": "v1", "propagationPolicy": "Background",
                                                                      "preconditions": {"uid": objet["metadata"]["uid"]}})


def lire_dossier(dossier, espace, application):
    """Tout est lu et vérifié avant le premier geste. Un seul fichier faux, et rien ne bouge."""
    voulus = {}
    for fichier in sorted(pathlib.Path(dossier).glob("[!.]*.json")):
        octets = fichier.read_bytes()
        try:
            o = json.loads(octets)
            sorte, meta = o["kind"], o["metadata"]
            nom = meta["name"]
            juste = SORTES[sorte][0] == o["apiVersion"] and NOM.fullmatch(nom) and meta.get("namespace", espace) == espace
            etiquettes, notes = meta.setdefault("labels", {}), meta.setdefault("annotations", {})
            etiquettes[ETIQUETTE], notes[EMPREINTE] = application, hashlib.sha256(octets).hexdigest()
        except (ValueError, KeyError, TypeError, AttributeError):
            juste = False
        if not juste:
            raise Invalide(f"{fichier.name} : objet refusé")
        if (sorte, nom) in voulus:
            raise Invalide(f"{fichier.name} : {sorte}/{nom} est décrit deux fois")
        voulus[sorte, nom] = o
    if not voulus:
        raise Invalide("dossier vide : je ne supprime pas tout")    # Une copie ratée ressemble à « on ne veut plus rien ».
    return dict(sorted(voulus.items(), key=lambda x: (list(SORTES).index(x[0][0]), x[0][1])))


def couvre(voulu, reel):
    """Tout ce que l'on demande est-il là ? Le serveur ajoute des dizaines de champs : ils ne nous regardent pas."""
    if isinstance(voulu, dict):
        return isinstance(reel, dict) and all(couvre(v, reel.get(k)) for k, v in voulu.items())
    if isinstance(voulu, list):
        return isinstance(reel, list) and len(voulu) == len(reel) and all(map(couvre, voulu, reel))
    return type(voulu) is type(reel) and voulu == reel or {type(voulu), type(reel)} == {int, float} and voulu == reel


def sante(objet):
    etat, voulues = objet.get("status") or {}, objet.get("spec", {}).get("replicas", 1)
    if any(c.get("type") == "Progressing" and c.get("status") == "False" for c in etat.get("conditions") or []):
        return "degrade"
    if etat.get("observedGeneration", 0) < objet["metadata"].get("generation", 0):
        return "en_cours"                                        # Cet état parle encore de la version d'avant.
    a_jour, disponibles, toutes = (etat.get(k, 0) for k in ("updatedReplicas", "availableReplicas", "replicas"))
    return "sain" if a_jour >= voulues and disponibles >= voulues and toutes <= a_jour else "en_cours"


def un_tour(dossier, cluster, application, reparer, elaguer):
    try:
        voulus = lire_dossier(dossier, cluster.espace, application)
    except (Invalide, OSError) as e:
        return {"etat": "invalide", "sante": "inconnu", "actions": [], "raison": str(e)}
    actions, santes = [], ["sain"]

    def noter(geste, sorte, nom):
        actions.append({"geste": geste, "objet": f"{sorte}/{nom}"})

    try:
        for (sorte, nom), voulu in voulus.items():
            try:
                reel = cluster.lire(sorte, nom)
                if reel and reel["metadata"].get("deletionTimestamp"):
                    santes.append("en_cours")                    # Il part. On le recréera au prochain tour.
                    continue
                if reel and (reel["metadata"].get("labels") or {}).get(ETIQUETTE) != application:
                    noter("refuser", sorte, nom)                 # Quelqu'un d'autre l'a créé : on n'y touche pas.
                    continue
                if not reel:
                    geste = "creer"
                elif (reel["metadata"].get("annotations") or {}).get(EMPREINTE) != voulu["metadata"]["annotations"][EMPREINTE]:
                    geste = "mettre_a_jour"                      # Le dossier a changé.
                elif not couvre(voulu, reel):
                    geste = "reparer" if reparer else "signaler"   # Le cluster a changé, pas le dossier.
                else:
                    geste = ""
                if geste and geste != "signaler":
                    reel = cluster.appliquer(voulu)
                if geste:
                    noter(geste, sorte, nom)
                if sorte == "Deployment":
                    santes.append(sante(reel))
            except Refus:
                noter("echouer", sorte, nom)
        if not any(a["geste"] in ("refuser", "echouer") for a in actions):      # On ne retire rien tant que le neuf n'est pas en place.
            for sorte in reversed(SORTES):
                for objet in sorted(cluster.les_notres(sorte, application), key=lambda o: o["metadata"]["name"]):
                    meta = objet["metadata"]
                    if (sorte, meta["name"]) in voulus or meta.get("deletionTimestamp"):
                        continue
                    if (meta.get("annotations") or {}).get(GARDER) == "true":
                        noter("garder", sorte, meta["name"])
                    elif not elaguer:
                        noter("signaler", sorte, meta["name"])
                    else:
                        try:
                            cluster.supprimer(sorte, objet)
                            noter("supprimer", sorte, meta["name"])
                        except Refus:
                            noter("echouer", sorte, meta["name"])
    except (OSError, ValueError) as e:
        return {"etat": "injoignable", "sante": "inconnu", "actions": actions, "raison": type(e).__name__}
    except Refus as e:
        return {"etat": "erreur", "sante": "inconnu", "actions": actions, "raison": f"HTTP {e}"}
    gestes = {a["geste"] for a in actions}
    etat = "erreur" if gestes & {"refuser", "echouer"} else "ecart" if "signaler" in gestes else "synchro"
    return {"etat": etat, "sante": next(s for s in ("degrade", "en_cours", "sain") if s in santes), "actions": actions}


def principal():
    env, arret = os.environ, threading.Event()
    for s in (signal.SIGTERM, signal.SIGINT):
        signal.signal(s, lambda *_: arret.set())
    cluster, periode, derniere = Cluster(env["KUBE_URL"], env["ESPACE"]), float(env.get("PERIODE_S", "0")), None
    while True:
        bilan = un_tour(sys.argv[1], cluster, env["APPLICATION"], env.get("REPARER") != "0", env.get("ELAGUER") != "0")
        ligne = json.dumps(bilan, ensure_ascii=False)
        if ligne != derniere:                                    # Un opérateur bavard n'est plus lu.
            print(ligne, flush=True)
            derniere = ligne
        if not periode:
            return CODES[bilan["etat"]]
        if arret.wait(periode):
            return 0


if __name__ == "__main__":
    sys.exit(principal())
