"""Corrigé : un modèle plus grand, la langue annoncée, les mots du métier, et le droit de ne rien entendre."""
import voix

TAILLE = "small"                                               # Trois à quatre fois plus lent que « base » : à réserver aux messages différés.
LANGUE = "fr"                                                  # Une langue fausse ne donne pas du charabia : elle donne une belle phrase inventée.
INDICE = "Parking du Port, parking des Halles, barrière, abonnement, dossier."
SILENCE_MAX = 0.6


def comprendre(son):
    """Rend le texte, ou None si personne n'a parlé."""
    if max(voix.presence(son)) < 0.5:                          # Moins cher, et plus sûr, que de demander à Whisper.
        return None
    texte, silence, _ = voix.transcrire(son, TAILLE, LANGUE, INDICE)
    return texte if texte and silence <= SILENCE_MAX else None
