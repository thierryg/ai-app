"""Lecteur SSE conforme au format : découpage quelconque, plusieurs lignes « data », commentaires, fins CRLF."""
import codecs


def lignes(morceaux):
    decodeur, reste = codecs.getincrementaldecoder("utf-8")(errors="replace"), ""
    for morceau in morceaux:
        reste += decodeur.decode(morceau)
        # Un « \r » final est ambigu : le « \n » qui le complète est peut-être dans le morceau suivant.
        garde = "\r" if reste.endswith("\r") else ""
        *completes, reste = reste.removesuffix("\r").replace("\r\n", "\n").replace("\r", "\n").split("\n")
        reste += garde
        yield from completes
    if reste.endswith("\r"):
        yield reste[:-1]


def evenements(morceaux):
    """Produit des couples (type, données) à chaque ligne vide."""
    genre, donnees = "message", []
    for ligne in lignes(morceaux):
        if not ligne:
            if donnees:
                yield genre, "\n".join(donnees)
            genre, donnees = "message", []
            continue
        champ, _, valeur = ligne.partition(":")  # Une ligne « : commentaire » donne un champ vide, ignoré.
        valeur = valeur.removeprefix(" ")
        if champ == "data":
            donnees.append(valeur)
        elif champ == "event":
            genre = valeur or "message"
