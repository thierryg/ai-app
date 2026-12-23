"""Relire un contrat d'outil avant que le modèle ne le lise."""
import re

VAGUES = {"data", "info", "infos", "nom", "valeur", "param", "x", "n", "cible"}


def defauts(contrat):
    f = contrat["function"]
    proprietes = f["parameters"].get("properties", {})
    liste = []
    if not re.fullmatch(r"[a-z][a-z0-9]*(_[a-z0-9]+)+", f["name"]):
        liste.append("nom : un verbe et un objet, par exemple lire_journal")
    phrases = [p for p in re.split(r"\.\s+|\.$", f.get("description", "")) if p]
    if len(phrases) < 2 or " ne " not in f" {f['description'].lower()} ":
        liste.append("description : dire à quoi l'outil sert, puis ce qu'il ne fait pas")
    for nom, regle in proprietes.items():
        if nom in VAGUES:
            liste.append(f"{nom} : nom trop vague")
        if not regle.get("description"):
            liste.append(f"{nom} : description absente")
        if regle.get("type") == "integer" and not {"minimum", "maximum"} <= regle.keys():
            liste.append(f"{nom} : bornes absentes")
    if set(f["parameters"].get("required", [])) != set(proprietes):
        liste.append("required : lister tous les paramètres")
    if f["parameters"].get("additionalProperties") is not False:
        liste.append("additionalProperties : doit valoir false")
    return liste


ETAT_DISQUE = {"type": "function", "function": {
    "name": "lire_espace_disque",
    "description": "Donne la place libre et le taux d'occupation d'un système de fichiers. Ne dit pas quels fichiers "
                   "prennent la place.",
    "parameters": {"type": "object", "properties": {
        "chemin": {"type": "string", "description": "Point de montage, en chemin absolu. Exemple : /var"},
        "delai_s": {"type": "integer", "minimum": 1, "maximum": 10, "description": "Durée maximale. 2 convient."}},
        "required": ["chemin", "delai_s"], "additionalProperties": False}}}
