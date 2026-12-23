"""Un petit validateur JSON Schema : il explique ce qui ne va pas, et où."""

TYPES = {"object": dict, "array": list, "string": str, "integer": int, "number": (int, float), "boolean": bool,
         "null": type(None)}


def controler(valeur, schema, chemin="$"):
    """Renvoie la liste des erreurs, vide si la valeur respecte le schéma."""
    # À compléter, dans cet ordre : type (un nom ou une liste), enum, minimum et maximum, minLength,
    # items, required, additionalProperties. Un piège attend du côté de True.
    if not isinstance(valeur, TYPES[schema["type"]]):
        return [f"{chemin} : {schema['type']} attendu"]
    return []
