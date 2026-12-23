"""Choisir des exemples sans tricher : équilibrés, variés, et jamais tirés des cas de notation."""
import re
import unicodedata


def normaliser(texte):
    """Même texte à la casse, aux accents, à la ponctuation et aux espaces près."""
    sans_accent = "".join(c for c in unicodedata.normalize("NFD", texte.lower()) if not unicodedata.combining(c))
    return " ".join(re.findall(r"\w+", sans_accent))


def choisir(vivier, etiquettes, par_etiquette=1):
    """Autant d'exemples pour chaque étiquette, entrelacés : la dernière ne doit pas dominer."""
    groupes = {e: [c for c in vivier if c["attendu"] == e][:par_etiquette] for e in etiquettes}
    if manque := [e for e, groupe in groupes.items() if len(groupe) < par_etiquette]:
        raise ValueError(f"pas assez d'exemples pour : {', '.join(manque)}")
    return [groupes[e][rang] for rang in range(par_etiquette) for e in etiquettes]


def fuites(exemples, cas):
    """Identifiants des cas de notation dont la réponse figure déjà dans le prompt."""
    connus = {normaliser(e["entree"]) for e in exemples}
    return [c["id"] for c in cas if normaliser(c["entree"]) in connus]
