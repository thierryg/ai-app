"""Contrôler un paquet Helm avant qu'il n'approche d'un cluster. python3 controler.py CHEMIN_DU_PAQUET [fichier de valeurs…]"""
import pathlib
import re
import subprocess
import sys

import yaml

CHARGES = ("Deployment", "StatefulSet", "DaemonSet", "Job")
SECRET = re.compile(r"PASS|SECRET|TOKEN|JETON|MOTDEPASSE|API_KEY", re.I)


def rendre(paquet, valeurs=()):
    """Ce que le cluster recevrait. On contrôle le résultat, jamais le modèle."""
    plus = [a for v in valeurs for a in ("-f", str(v))]
    r = subprocess.run(["helm", "template", "essai", str(paquet), *plus], capture_output=True, text=True, check=False)
    if r.returncode:
        raise SystemExit(f"helm : {r.stderr.strip()}")
    return [o for o in yaml.safe_load_all(r.stdout) if o]


def correspond(selecteur, etiquettes):
    return bool(selecteur) and all(etiquettes.get(k) == v for k, v in selecteur.items())


def controler_conteneur(c, pod):
    image, ressources, garde = c.get("image", ""), c.get("resources") or {}, c.get("securityContext") or {}
    registre, _, reste = image.partition("/")
    if not reste or not (set(".:") & set(registre) or registre == "localhost"):
        yield f"image « {image} » sans registre : le cluster ira la chercher sur Docker Hub"
    if "@sha256:" not in image and (":" not in reste or image.endswith(":latest")):
        yield f"image « {image} » sans version : deux nœuds peuvent faire tourner deux programmes"
    if not {"cpu", "memory"} <= set(ressources.get("requests") or {}):
        yield "requests absent : l'ordonnanceur place ce pod à l'aveugle"
    if "memory" not in (ressources.get("limits") or {}):
        yield "limite de mémoire absente : une fuite emportera ses voisins"
    if garde.get("allowPrivilegeEscalation") is not False or (garde.get("capabilities") or {}).get("drop") != ["ALL"] or not garde.get("readOnlyRootFilesystem"):
        yield "securityContext incomplet"
    if not {**(pod.get("securityContext") or {}), **garde}.get("runAsNonRoot"):
        yield "peut tourner en administrateur"
    if c.get("ports") and not c.get("readinessProbe"):
        yield "readinessProbe absente : le trafic arrive avant que le programme soit prêt"
    if c.get("livenessProbe") and c.get("livenessProbe", {}).get("httpGet") == (c.get("readinessProbe") or {}).get("httpGet"):
        yield "la même question pour « vivant » et « prêt » : une panne de la base tuera les pods"
    for e in c.get("env") or []:
        if SECRET.search(e["name"]) and e.get("value"):
            yield f"{e['name']} est écrit en clair"


def controler(objets):
    """Rend des couples (objet, faute)."""
    fautes, par = [], lambda sorte: [o for o in objets if o["kind"] == sorte]
    etiquettes = [o["spec"]["template"]["metadata"].get("labels", {}) for s in CHARGES for o in par(s)]
    for sorte in CHARGES:
        for o in par(sorte):
            nom, pod = f"{sorte}/{o['metadata']['name']}", o["spec"]["template"]["spec"]
            if pod.get("automountServiceAccountToken") is not False:
                fautes.append((nom, "reçoit une clé du cluster sans en avoir besoin"))
            if pod.get("hostNetwork") or pod.get("hostPID") or any("hostPath" in v for v in pod.get("volumes") or []):
                fautes.append((nom, "touche à la machine hôte"))
            for c in [*(pod.get("initContainers") or []), *pod["containers"]]:
                fautes += [(nom, f"{c['name']} : {f}") for f in controler_conteneur(c, pod)]
            if o["spec"].get("replicas", 1) > 1 and not any(correspond(p["spec"]["selector"].get("matchLabels"), o["spec"]["template"]["metadata"]["labels"]) for p in par("PodDisruptionBudget")):
                fautes.append((nom, "plusieurs copies, mais aucun PodDisruptionBudget : une maintenance peut toutes les arrêter"))
    for o in par("Secret"):
        fautes.append((f"Secret/{o['metadata']['name']}", "un secret n'a rien à faire dans Git : base64 n'est pas un chiffrement"))
    services = {o["metadata"]["name"]: o for o in par("Service")}
    for nom, o in services.items():
        if not any(correspond(o["spec"].get("selector"), e) for e in etiquettes):
            fautes.append((f"Service/{nom}", "ne désigne aucun pod"))
    for o in par("Ingress"):
        for regle in o["spec"].get("rules") or []:
            for chemin in regle["http"]["paths"]:
                if chemin["backend"]["service"]["name"] not in services:
                    fautes.append((f"Ingress/{o['metadata']['name']}", "mène à un service qui n'existe pas"))
    tout = [p["spec"] for p in par("NetworkPolicy") if not p["spec"].get("podSelector") and not p["spec"].get("ingress") and not p["spec"].get("egress")]
    if {"Ingress", "Egress"} - {t for p in tout for t in p.get("policyTypes", [])}:
        fautes.append(("NetworkPolicy", "aucune règle ne ferme tout par défaut, dans les deux sens"))
    return fautes


if __name__ == "__main__":
    lus = rendre(pathlib.Path(sys.argv[1]), sys.argv[2:])
    trouvees = controler(lus)
    for ou, quoi in trouvees:
        print(f"  {ou:24} {quoi}")
    print(f"{len(lus)} objets, {len(trouvees)} faute(s)")
    sys.exit(bool(trouvees))
