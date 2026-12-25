"""Compare toutes les façons d'obtenir la fiche, sur le même test.

    python3 comparer.py [--adapte sobre] [--grand http://127.0.0.1:11700/v1 --modele q4_k_m]

Voisins : aucune IA générative, la ligne d'entraînement la plus ressemblante donne le code.
Consigne : le modèle reçoit la nomenclature, et des exemples fixes.
Recherche : le modèle reçoit les six lignes d'entraînement les plus ressemblantes.
Adapté : le petit modèle, avec LoRA et une consigne d'une ligne.
"""
import argparse
import collections
import json
import math
import re
import time
import urllib.request

from commun import COURTE, LONGUE, SORTIES, charger, generer, lignes, messages, noter, texte


class Recherche:
    """TF-IDF sur des morceaux de trois lettres : une recherche simple, sans modèle."""

    def __init__(self, exemples):
        self.exemples = exemples
        paquets = [self.morceaux(e["ligne"]) for e in exemples]
        presence = collections.Counter(m for p in paquets for m in p)
        self.poids = {m: math.log(len(exemples) / n) for m, n in presence.items()}
        self.vecteurs = [self.vecteur(p) for p in paquets]

    @staticmethod
    def morceaux(ligne):
        ligne = ligne.split(" ", 1)[1].lower()
        return collections.Counter(ligne[i:i + 3] for i in range(len(ligne) - 2))

    def vecteur(self, paquet):
        v = {m: n * self.poids.get(m, 0) for m, n in paquet.items()}
        norme = math.sqrt(sum(x * x for x in v.values())) or 1
        return {m: x / norme for m, x in v.items()}

    def proches(self, ligne, k):
        q = self.vecteur(self.morceaux(ligne))
        notes = [sum(x * v.get(m, 0) for m, x in q.items()) for v in self.vecteurs]
        return [self.exemples[i] for i in sorted(range(len(notes)), key=lambda i: -notes[i])[:k]]

    def varies(self, ligne, k):
        """Les plus proches, mais un seul exemple par code : sinon les six se ressemblent trop."""
        vus, sortie = set(), []
        for e in self.proches(ligne, 200):
            if e["fiche"]["code"] not in vus:
                vus.add(e["fiche"]["code"])
                sortie.append(e)
        return sortie[:k][::-1]                                   # Le plus proche en dernier, juste avant la question.


def voisins(recherche, ligne):
    """Sans modèle : le code du voisin, l'urgence par la règle, et la cible au même endroit que chez le voisin."""
    v = recherche.proches(ligne, 1)[0]
    mots, modele = re.findall(r"[\w./-]*\w", ligne), re.findall(r"[\w./-]*\w", v["ligne"])
    place = next((i for i, m in enumerate(modele) if v["fiche"]["target"] in m), 0)
    code = v["fiche"]["code"]
    return texte({"code": code, "target": mots[min(place, len(mots) - 1)], "urgency": "none" if code == "N0" else "high" if ligne.startswith("prod-") else "low"})


def demander(url, modele, conversation):
    corps = json.dumps({"model": modele, "messages": conversation, "temperature": 0, "max_tokens": 80}).encode()
    with urllib.request.urlopen(urllib.request.Request(f"{url}/chat/completions", corps, {"Content-Type": "application/json"}), timeout=120) as r:
        d = json.load(r)
    return d["choices"][0]["message"]["content"], d["usage"]["prompt_tokens"]


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--adapte")
    p.add_argument("--grand")
    p.add_argument("--modele", default="modele")
    p.add_argument("--jeu", default="test.jsonl")
    a = p.parse_args()
    exemples, r = lignes(a.jeu), Recherche(lignes("entrainement.jsonl"))
    fixes = r.varies(exemples[0]["ligne"], 4)
    resultats = {}

    def note(nom, reponses, lus, duree):
        resultats[nom] = {**noter(exemples, reponses), "lus": round(lus), "duree_s": round(duree, 3), "reponses": reponses}
        n = resultats[nom]
        print(f"{nom:28} {n['lisibles']:8.0%} {n['exactes']:7.0%} {n['code']:5.0%} {n['cible']:6.0%} {n['urgence']:8.0%} {n['lus']:6} {n['duree_s']:7.3f}", flush=True)

    print(f"{'':28} {'lisibles':>8} {'exactes':>7} {'code':>5} {'cible':>6} {'urgence':>8} {'lus':>6} {'s/ligne':>7}")
    debut = time.perf_counter()
    note("voisins, sans IA", [voisins(r, e["ligne"]) for e in exemples], 0, (time.perf_counter() - debut) / len(exemples))
    facons = {"consigne": lambda l: messages(l, LONGUE), "consigne et 4 exemples": lambda l: messages(l, LONGUE, fixes),
              "recherche de 6 exemples": lambda l: messages(l, LONGUE, r.varies(l, 6))}
    if a.grand:
        for nom, facon in facons.items():
            debut, recus = time.perf_counter(), [demander(a.grand, a.modele, facon(e["ligne"])) for e in exemples]
            note(f"grand, {nom}", [x for x, _ in recus], sum(n for _, n in recus) / len(recus), (time.perf_counter() - debut) / len(recus))
    else:
        modele, jetons = charger()
        for nom, facon in facons.items():
            note(f"petit, {nom}", *generer(modele, jetons, [facon(e["ligne"]) for e in exemples]))
    if a.adapte:
        modele, jetons = charger(str(SORTIES / a.adapte))
        note("petit, adapté", *generer(modele, jetons, [messages(e["ligne"], COURTE) for e in exemples]))
    (SORTIES / f"comparaison-{'grand' if a.grand else 'petit'}.json").write_text(json.dumps(resultats, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
