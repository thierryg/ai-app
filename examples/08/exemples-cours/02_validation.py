"""Un petit validateur : la partie de JSON Schema utile aux arguments d'un outil."""
TYPES = {"string": str, "integer": int, "boolean": bool}
CONTRAT = {"fichier": {"type": "string", "maxLength": 40}, "lignes": {"type": "integer", "minimum": 1, "maximum": 200}}


def defauts(arguments, contrat):
    if not isinstance(arguments, dict):
        return ["un objet est attendu"]
    liste = [f"{nom} : manquant" for nom in contrat if nom not in arguments]
    liste += [f"{nom} : inconnu" for nom in arguments if nom not in contrat]
    for nom, regle in contrat.items():
        valeur = arguments.get(nom)
        if nom not in arguments:
            continue
        if type(valeur) is not TYPES[regle["type"]]:             # isinstance(True, int) serait vrai.
            liste.append(f"{nom} : {regle['type']} attendu")
        elif not regle.get("minimum", valeur) <= valeur <= regle.get("maximum", valeur):
            liste.append(f"{nom} : de {regle['minimum']} à {regle['maximum']}")
        elif isinstance(valeur, str) and len(valeur) > regle.get("maxLength", len(valeur)):
            liste.append(f"{nom} : {regle['maxLength']} caractères au plus")
    return liste


for essai in ({"fichier": "web.log", "lignes": 20}, {"fichier": "web.log", "lignes": 9999},
              {"fichier": "web.log", "lignes": True}, {"fichier": "web.log", "ligne": 5},
              {"fichier": "../../etc/passwd", "lignes": 5}):
    print(essai, "→", defauts(essai, CONTRAT) or "conforme")
