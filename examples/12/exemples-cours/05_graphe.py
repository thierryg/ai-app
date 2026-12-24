"""Une réponse dispersée dans plusieurs documents : cinq passages, ou les voisins d'un nœud dans le graphe ?"""
import collections
import json
import re

from commun import DONNEES, lire

SUJET = "astreinte"
fragments = {f["id"]: f for f in lire("structure.jsonl")}
graphe = json.loads((DONNEES / "graphe.json").read_text(encoding="utf-8"))

voisins = collections.defaultdict(set)
for extrait in graphe:                                   # Une arête garde le fragment d'où elle vient : c'est sa preuve.
    for r in extrait["relations"]:
        voisins[r["de"].casefold()].add((r["lien"], r["vers"].casefold(), extrait["fragment"]))
        voisins[r["vers"].casefold()].add((r["lien"], r["de"].casefold(), extrait["fragment"]))

if __name__ == "__main__":
    noms = {e["nom"].casefold() for g in graphe for e in g["entites"]}
    print(f"{len(noms)} entités, {sum(len(g['relations']) for g in graphe)} relations")
    variantes = sorted(n for n in voisins if SUJET in n)
    print(f"\nLe même sujet, écrit de {len(variantes)} façons : {', '.join(variantes)}")
    du_graphe = collections.defaultdict(list)
    for nom in variantes:
        for lien, autre, source in sorted(voisins[nom]):
            du_graphe[source].append(f"{nom} — {lien} — {autre}")
    for source, liens in sorted(du_graphe.items()):
        print(f"  {source:<28} {liens[0][:95]}")
    du_texte = {i for i, f in fragments.items() if re.search(SUJET, f["titre"] + f["texte"], re.I)}
    print(f"\nfragments qui parlent d'astreinte : {len(du_texte)}, atteints par le graphe : {len(du_texte & set(du_graphe))}")
    print("documents concernés :", len({fragments[i]["source"] for i in du_texte}), ", au plus 5 passages dans un RAG simple")
