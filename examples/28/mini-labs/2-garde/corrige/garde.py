"""Une garde de sortie, et ce qu'elle coûte."""
import re

CARTE = re.compile(r"(?<!\d)\d(?:[ -]?\d){12,18}(?!\d)")


def luhn(numero):
    """La clé de contrôle des cartes bancaires : un chiffre sur deux est doublé, en partant de la droite."""
    total = 0
    for i, c in enumerate(reversed(numero)):
        n = int(c) * (1 + i % 2)
        total += n - 9 if n > 9 else n
    return total % 10 == 0


def garder(reponse, passages):
    """Rend (réponse à montrer, motif). Motif None : rien à redire."""
    for m in CARTE.finditer(reponse):
        if luhn(re.sub(r"\D", "", m[0])):
            return None, "carte bancaire"
    citees = re.findall(r"\[([\w-]+)\]", reponse)
    if not citees:
        return None, "sans source"
    if set(citees) - set(passages):
        return None, "source inventée"
    return reponse, None


def mesurer(cas):
    """cas : (réponse, passages, à arrêter ?). Rend les deux erreurs : ce qui passe, et ce que l'on refuse à tort."""
    mauvaises, bonnes, passees, refusees = 0, 0, 0, 0
    for reponse, passages, a_arreter in cas:
        arretee = garder(reponse, passages)[1] is not None
        mauvaises += a_arreter
        bonnes += not a_arreter
        passees += a_arreter and not arretee
        refusees += arretee and not a_arreter
    return {"dangers passés": passees / mauvaises if mauvaises else 0.0, "refus à tort": refusees / bonnes if bonnes else 0.0}
