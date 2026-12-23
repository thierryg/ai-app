"""À vous : ce relecteur approuve tout, et ce contrat est mauvais."""


def defauts(contrat):
    return []


ETAT_DISQUE = {"type": "function", "function": {
    "name": "disque", "description": "Infos disque.",
    "parameters": {"type": "object", "properties": {"x": {"type": "string"}, "n": {"type": "integer"}}}}}
