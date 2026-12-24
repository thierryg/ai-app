"""python3 verifier.py depart/fiche.md : une fiche de modèle utile dit ce qui NE marche PAS, et d'où vient chaque nombre."""
import re
import sys

SECTIONS = ["Identité", "Usage prévu", "Usages exclus", "Mesures", "Limites connues", "Données", "Responsable et revue"]


def verifier(texte):
    parties = dict(re.findall(r"^## (.+?)\n(.*?)(?=^## |\Z)", texte, re.M | re.S))
    for s in SECTIONS:
        contenu = parties.get(s, "").strip()
        if not contenu:
            yield f"section « {s} » absente ou vide"
        elif "À COMPLÉTER" in contenu:
            yield f"section « {s} » à compléter"
    for ligne in parties.get("Mesures", "").splitlines():
        cellules = [c.strip() for c in ligne.strip("|").split("|")]
        if len(cellules) >= 3 and re.search(r"\d", cellules[1]) and not cellules[-1]:
            yield f"nombre sans source : {cellules[0]}"
    if len(re.findall(r"^- ", parties.get("Limites connues", ""), re.M)) < 3:
        yield "moins de trois limites : cherchez encore"
    for mot in re.findall(r"(?i)\b(performant|révolutionnaire|fiable à 100|état de l'art|sans biais|garanti\w*)\b", texte):
        yield f"« {mot} » : une fiche décrit, elle ne vend pas"


if __name__ == "__main__":
    fautes = list(verifier(open(sys.argv[1], encoding="utf-8").read()))
    print("\n".join(fautes) or "fiche complète. Reste la vraie question : est-elle vraie ?")
    sys.exit(bool(fautes))
