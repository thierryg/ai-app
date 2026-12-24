"""Couper tous les 500 caractères : la référence d'un côté, son délai de l'autre."""
from commun import lire

naif, structure = lire("naif.jsonl"), lire("structure.jsonl")
rang = next(i for i, f in enumerate(naif) if "SW-4632-C" in f["texte"])
print("Quel est le délai de livraison du SW-4632-C ?\n")
print("découpage naïf, fin du morceau trouvé :\n   …" + naif[rang]["texte"][-190:].replace("\n", "\n    "))
print("\ndébut du morceau suivant :\n   " + naif[rang + 1]["texte"][:62] + "…")
print("\ndécoupage structuré, le fragment entier :\n   " + next(f["texte"] for f in structure if "SW-4632-C" in f["texte"]))

coupes = sum(not a["texte"].rstrip().endswith((".", "|", "```")) for a, b in zip(naif, naif[1:]) if a["source"] == b["source"])
print(f"\n{coupes} coupures sur {sum(a['source'] == b['source'] for a, b in zip(naif, naif[1:]))} tombent au milieu d'une phrase")
