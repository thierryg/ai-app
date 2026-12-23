"""Un prompt est du code : une version, une empreinte, une différence lisible."""
import difflib
import hashlib

AVANT = "Classe le message.\nRéponds par un seul mot.\nEn cas de doute, choisis logiciel.\n"
APRES = "Classe le message.\nRéponds par un seul mot. \nEn cas de doute, choisis logiciel.\n"

print("égaux à l'œil ?  ", AVANT.split() == APRES.split())
for nom, texte in (("avant", AVANT), ("après", APRES)):
    print(f"empreinte {nom} :", hashlib.sha256(texte.encode()).hexdigest()[:12])
for ligne in difflib.unified_diff(AVANT.splitlines(), APRES.splitlines(), "avant", "après", lineterm="", n=0):
    print(repr(ligne) if ligne[0] in "+-" and ligne[:3] not in ("+++", "---") else ligne)
