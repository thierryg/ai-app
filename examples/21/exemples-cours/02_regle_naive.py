"""Une règle a des bogues, elle aussi. Trois façons de chercher « 14 » et « deux jours » dans une réponse."""
import re

REPONSES = [("14", "Au moins 14 caractères.", True), ("14", "Règle en vigueur depuis 2014.", False),
            ("deux jours", "Sous deux jours.", True), ("deux jours", "Sous 2 jours.", True), ("deux jours", "En vingt-deux jours.", False)]
FORMES = {"14": ["14", "quatorze"], "deux jours": ["deux jours", "2 jours"]}


def naive(valeur, texte):
    return valeur in texte.lower()


def mot_entier(valeur, texte):
    return re.search(rf"(?<!\w){re.escape(valeur)}(?!\w)", texte.lower()) is not None


def formes(valeur, texte):
    return any(re.search(rf"(?<![\w-]){re.escape(x)}(?!\w)", texte.lower()) for x in FORMES[valeur])


print(f"{'réponse':<32}{'attendu':<9}{'naïve':<9}{'entier':<9}{'formes'}")
for valeur, texte, attendu in REPONSES:
    verdicts = [regle(valeur, texte) for regle in (naive, mot_entier, formes)]
    print(f"{texte:<32}{'bon' if attendu else 'faux':<9}", *(f"{'ok' if v == attendu else 'ERREUR':<8}" for v in verdicts))
