"""À vous : choisir des exemples pour un prompt, sans déséquilibre ni fuite."""


def choisir(vivier, etiquettes, par_etiquette=1):
    return vivier[:len(etiquettes) * par_etiquette]  # Que se passe-t-il si le vivier est trié par étiquette ?


def fuites(exemples, cas):
    connus = {e["entree"] for e in exemples}
    return [c["id"] for c in cas if c["entree"] in connus]  # Une majuscule suffit à cacher la fuite.
