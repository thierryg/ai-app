"""Qui peut parler à qui ? Lit des NetworkPolicy et affiche la réponse. python3 joindre.py regles.yaml

Les règles s'AJOUTENT. Un pod qu'aucune ne désigne accepte tout. Un pod désigné n'accepte que ce qu'elles nomment.
Couvert : matchLabels, ports numériques, protocoles. Pas ipBlock, matchExpressions, endPort ni les ports nommés : dans ce cas, on refuse de répondre.
"""
import sys

import yaml

ICI = "atelier"
PODS = {"web": (ICI, {"app": "web"}), "api": (ICI, {"app": "api"}), "base": (ICI, {"app": "base"}), "intrus": (ICI, {"app": "intrus"}),
        "dehors": ("entree", {"app": "relais"}), "dns": ("kube-system", {"k8s-app": "kube-dns"}), "voisin": ("kube-system", {"app": "autre"})}


def convient(selecteur, etiquettes):
    if set(selecteur) - {"matchLabels"}:
        raise ValueError(f"sélecteur non couvert : {selecteur}")
    return all(etiquettes.get(k) == v for k, v in (selecteur.get("matchLabels") or {}).items())


def pair_convient(pair, espace, etiquettes):
    """Dans UN élément, les deux sélecteurs sont un « et ». Deux éléments de la liste sont un « ou »."""
    if set(pair) - {"podSelector", "namespaceSelector"}:
        raise ValueError(f"pair non couvert : {pair}")
    bon_espace = convient(pair["namespaceSelector"] or {}, {"kubernetes.io/metadata.name": espace}) if "namespaceSelector" in pair else espace == ICI
    return bon_espace and convient(pair.get("podSelector") or {}, etiquettes)


def permet(regle, cle, autre, port, protocole):
    pairs, ports = regle.get(cle), regle.get("ports")
    if any(not isinstance(p.get("port"), int) for p in ports or []):
        raise ValueError("seuls les ports numériques sont couverts")
    return (not pairs or any(pair_convient(p, *autre) for p in pairs)) and (not ports or any(p["port"] == port and p.get("protocol", "TCP") == protocole for p in ports))


def ouvert(regles, source, cible, port, protocole="TCP"):
    for sens, cle, lui, autre in (("Egress", "to", source, cible), ("Ingress", "from", cible, source)):
        espace, etiquettes = PODS[lui]
        concernes = [r["spec"] for r in regles if espace == ICI and convient(r["spec"]["podSelector"], etiquettes)
                     and sens in r["spec"].get("policyTypes", ["Ingress"] + ["Egress"] * ("egress" in r["spec"]))]
        if concernes and not any(permet(x, cle, PODS[autre], port, protocole) for s in concernes for x in s.get(sens.lower()) or []):
            return False
    return True


if __name__ == "__main__":
    lues = [o for o in yaml.safe_load_all(open(sys.argv[1], encoding="utf-8")) if o]
    for but, p, t in (("web", 8080, "TCP"), ("api", 8000, "TCP"), ("base", 5432, "TCP"), ("dns", 53, "UDP")):
        print(f"{but:5} {p:5}/{t} ←", ", ".join(s for s in PODS if s != but and ouvert(lues, s, but, p, t)) or "personne")
