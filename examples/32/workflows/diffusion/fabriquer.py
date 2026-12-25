"""Un workflow ComfyUI, vu comme un graphe : le vérifier, l'expliquer, le lancer, en changer un réglage.

    python3 fabriquer.py --expliquer                           # sans ComfyUI
    python3 fabriquer.py --regler 5.steps=8 --regler 5.seed=7 --sortie voiture.png
"""
import argparse
import json
import os
import pathlib
import sys
import time
import urllib.error
import urllib.parse
import urllib.request

ICI = pathlib.Path(__file__).resolve().parent
ADRESSE = os.environ.get("COMFYUI", "http://127.0.0.1:8188")
ROLES = {"CheckpointLoaderSimple": "charge le modèle : le débruiteur, le lecteur de texte et le traducteur d'images", "CLIPTextEncode": "change une phrase en nombres",
         "EmptyLatentImage": "prépare une petite image vide, 8 fois plus petite que l'image finale", "KSampler": "part du bruit et l'enlève, étape par étape",
         "VAEDecode": "agrandit le résultat en vraie image", "SaveImage": "écrit le fichier"}


# Ce qui sort de chaque nœud, dans l'ordre, et ce que chaque entrée attend. C'est ce que ComfyUI montre par des couleurs.
SORTIES = {"CheckpointLoaderSimple": ("MODEL", "CLIP", "VAE"), "CLIPTextEncode": ("CONDITIONING",), "EmptyLatentImage": ("LATENT",), "KSampler": ("LATENT",), "VAEDecode": ("IMAGE",), "SaveImage": ()}
ATTENDUS = {"clip": "CLIP", "model": "MODEL", "vae": "VAE", "positive": "CONDITIONING", "negative": "CONDITIONING", "latent_image": "LATENT", "samples": "LATENT", "images": "IMAGE"}


class Refus(ValueError):
    pass


def liens(noeud):
    """Les entrées qui viennent d'un autre nœud s'écrivent [« numéro du nœud », numéro de sortie]."""
    return {nom: v[0] for nom, v in noeud["inputs"].items() if isinstance(v, list) and len(v) == 2 and isinstance(v[0], str)}


def ordonner(graphe):
    """L'ordre d'exécution : un nœud attend tous ceux dont il dépend. Un cercle n'a pas d'ordre."""
    ordre, reste = [], dict(graphe)
    for n, noeud in graphe.items():
        for nom, source in liens(noeud).items():
            if source not in graphe:
                raise Refus(f"nœud {n}, entrée « {nom} » : le nœud {source} n'existe pas")
    while reste:
        prets = [n for n in reste if all(s in ordre for s in liens(reste[n]).values())]
        if not prets:
            raise Refus("les nœuds " + ", ".join(reste) + " s'attendent en cercle")
        ordre += prets
        for n in prets:
            del reste[n]
    return ordre


def verifier(graphe):
    """Tous les reproches d'un coup, sans lancer le moindre calcul."""
    reproches = []
    try:
        ordonner(graphe)
    except Refus as e:
        reproches.append(str(e))
    for n, noeud in graphe.items():
        for nom, v in noeud["inputs"].items():
            if nom not in liens(noeud):
                if nom in ATTENDUS:
                    reproches.append(f"nœud {n}, entrée « {nom} » : il faut un lien, pas une valeur")
                continue
            sorties = SORTIES.get(graphe.get(v[0], {}).get("class_type"), ())
            recu = sorties[v[1]] if v[1] < len(sorties) else "rien"
            if v[0] in graphe and recu != ATTENDUS.get(nom):
                reproches.append(f"nœud {n}, entrée « {nom} » : attend {ATTENDUS.get(nom)}, reçoit {recu} du nœud {v[0]}")
    if not any(noeud["class_type"] == "SaveImage" for noeud in graphe.values()):
        reproches.append("aucun nœud n'écrit l'image")
    return reproches


def regler(graphe, reglage):
    """« 5.steps=8 » change l'entrée steps du nœud 5."""
    chemin, _, valeur = reglage.partition("=")
    n, _, nom = chemin.partition(".")
    if n not in graphe or nom not in graphe[n]["inputs"] or nom in liens(graphe[n]):
        raise Refus(f"réglage inconnu : {chemin}")
    ancien = graphe[n]["inputs"][nom]
    try:
        graphe[n]["inputs"][nom] = type(ancien)(valeur)
    except ValueError:
        raise Refus(f"{chemin} attend une valeur comme {ancien!r}") from None


def expliquer(graphe):
    for n in ordonner(graphe):
        noeud = graphe[n]
        reglages = {k: v for k, v in noeud["inputs"].items() if k not in liens(noeud)}
        print(f"{n}. {noeud['class_type']} : {ROLES.get(noeud['class_type'], 'rôle inconnu')}")
        if liens(noeud):
            print("     reçoit " + ", ".join(f"{nom} du nœud {s}" for nom, s in liens(noeud).items()))
        if reglages:
            print("     réglages " + ", ".join(f"{k} = {v}" for k, v in reglages.items()))


def demander(chemin, corps=None):
    r = urllib.request.Request(ADRESSE + chemin, json.dumps(corps).encode() if corps else None, {"Content-Type": "application/json"})
    with urllib.request.urlopen(r, timeout=30) as reponse:
        return reponse.read()


def lancer(graphe, limite=1800):
    try:
        numero = json.loads(demander("/api/prompt", {"prompt": graphe}))["prompt_id"]
    except urllib.error.HTTPError as e:                        # ComfyUI vérifie aussi : il nomme le nœud et l'entrée en faute.
        raise Refus(e.read().decode()[:400]) from None
    debut = time.monotonic()
    while time.monotonic() - debut < limite:
        histoire = json.loads(demander("/api/history/" + numero)).get(numero)
        if histoire and histoire["status"]["completed"]:
            image = next(i for sortie in histoire["outputs"].values() for i in sortie.get("images", []))
            return demander("/api/view?" + urllib.parse.urlencode({k: image[k] for k in ("filename", "subfolder", "type")})), time.monotonic() - debut
        if histoire and histoire["status"]["status_str"] == "error":
            raise Refus("ComfyUI s'est arrêté : voir docker logs cursus-comfyui")
        time.sleep(0.5)
    raise Refus("trop long")


if __name__ == "__main__":
    a = argparse.ArgumentParser()
    a.add_argument("--graphe", default=ICI / "graphe.json", type=pathlib.Path)
    a.add_argument("--regler", action="append", default=[])
    a.add_argument("--expliquer", action="store_true")
    a.add_argument("--sortie", default="image.png")
    o = a.parse_args()
    graphe = json.loads(o.graphe.read_text(encoding="utf-8"))
    try:
        for r in o.regler:
            regler(graphe, r)
        if reproches := verifier(graphe):
            raise Refus("\n         ".join(reproches))
        if o.expliquer:
            expliquer(graphe)
        else:
            image, duree = lancer(graphe)
            pathlib.Path(o.sortie).write_bytes(image)
            print(f"{o.sortie} : {len(image) // 1000} ko, {duree:.0f} s")
    except Refus as e:
        sys.exit(f"refusé : {e}")
