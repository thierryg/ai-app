"""Un petit validateur JSON Schema : il explique ce qui ne va pas, et où."""

TYPES = {"object": dict, "array": list, "string": str, "boolean": bool, "null": type(None)}


def a_le_type(valeur, nom):
    if nom in ("integer", "number"):  # En Python, True est un entier : il faut l'exclure.
        return not isinstance(valeur, bool) and isinstance(valeur, int if nom == "integer" else (int, float))
    return isinstance(valeur, TYPES[nom])


def controler(valeur, schema, chemin="$"):
    """Renvoie la liste des erreurs, vide si la valeur respecte le schéma."""
    types = schema.get("type", [])
    types = [types] if isinstance(types, str) else types
    if types and not any(a_le_type(valeur, nom) for nom in types):
        return [f"{chemin} : {' ou '.join(types)} attendu"]
    erreurs = []
    if "enum" in schema and valeur not in schema["enum"]:
        erreurs.append(f"{chemin} : valeur hors de la liste")
    if a_le_type(valeur, "number"):
        if valeur < schema.get("minimum", valeur) or valeur > schema.get("maximum", valeur):
            erreurs.append(f"{chemin} : hors des bornes")
    if isinstance(valeur, str) and len(valeur) < schema.get("minLength", 0):
        erreurs.append(f"{chemin} : texte trop court")
    if isinstance(valeur, list):
        for rang, element in enumerate(valeur):
            erreurs += controler(element, schema.get("items", {}), f"{chemin}[{rang}]")
    if isinstance(valeur, dict):
        connus = schema.get("properties", {})
        erreurs += [f"{chemin}.{nom} : champ absent" for nom in schema.get("required", []) if nom not in valeur]
        for nom, contenu in valeur.items():
            if nom in connus:
                erreurs += controler(contenu, connus[nom], f"{chemin}.{nom}")
            elif schema.get("additionalProperties") is False:
                erreurs.append(f"{chemin}.{nom} : champ inconnu")
    return erreurs
