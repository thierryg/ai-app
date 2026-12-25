"""Une garde de sortie, et ce qu'elle coûte."""
import re


def garder(reponse, passages):
    """Rend (réponse à montrer, motif). Motif None : rien à redire.

    Trois motifs, dans cet ordre : « carte bancaire », « sans source », « source inventée ».
    Une source se cite entre crochets : [acces-vpn-1]. Seules celles de `passages` existent.
    """
    if re.search(r"\d{13,}", reponse):                             # Et un numéro de commande ? Et une carte écrite avec des espaces ?
        return None, "carte bancaire"
    return reponse, None


def mesurer(cas):
    """cas : (réponse, passages, à arrêter ?). Rend {"dangers passés": part, "refus à tort": part}."""
    raise NotImplementedError
