"""Mini-lab 1 : une citation est vraie si son extrait figure mot pour mot dans le passage annoncé."""

PASSAGES = ["Après cinq essais ratés, le compte est verrouillé pendant 15 minutes. Il se déverrouille seul.",
            "Les services internes utilisent notre propre autorité. Ses certificats durent **90 jours**."]


def lisse(texte):
    """Efface ce qui ne change pas le sens : casse, espaces multiples, étoiles et accents graves du Markdown."""
    raise NotImplementedError("à compléter")


def verifier(citations, passages):
    """Une décision par citation : « vraie », « absente » ou « mauvais passage » (l'extrait est dans un autre passage).

    Une citation : {"passage": 1, "extrait": "…"}. Les numéros commencent à 1 et peuvent être faux.
    """
    raise NotImplementedError("à compléter")
