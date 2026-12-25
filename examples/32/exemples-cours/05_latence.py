"""Une réponse vocale : attendre la fin de chaque étape, ou faire couler. python3 05_latence.py"""
ATTENTE, TRANSCRIRE, PREMIER_JETON, PAR_JETON, VOIX_PAR_MOT = 600, 700, 300, 25, 12       # En millisecondes, à remplacer par vos mesures.


def attente(phrases, couler, courte=False):
    """Le temps entre la fin de la question et le premier son. phrases : nombre de mots de chacune."""
    jetons = lambda mots: round(mots * 1.4)
    if couler:
        premiere = min(phrases[0], 8) if courte else phrases[0]
        return ATTENTE + TRANSCRIRE + PREMIER_JETON + jetons(premiere) * PAR_JETON + premiere * VOIX_PAR_MOT
    return ATTENTE + TRANSCRIRE + PREMIER_JETON + jetons(sum(phrases)) * PAR_JETON + sum(phrases) * VOIX_PAR_MOT


if __name__ == "__main__":
    for nom, phrases in (("réponse courte", [9]), ("réponse moyenne", [18, 20, 15]), ("longue explication", [25, 30, 28, 26, 24, 31])):
        print(f"{nom:19} tout attendre {attente(phrases, False) / 1000:4.1f} s   par phrases {attente(phrases, True) / 1000:4.1f} s   première phrase coupée {attente(phrases, True, True) / 1000:4.1f} s")
