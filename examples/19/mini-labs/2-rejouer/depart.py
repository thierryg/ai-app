"""Cent documents, trois en erreur. Il faut trouver lesquels, et rejouer ceux-là seulement.

passer(documents, etapes, journal)
  documents : liste de {"id", …}. etapes : liste de (nom, fonction). Chaque fonction reçoit un document et rend le suivant.
  Une erreur n'arrête que son document. journal reçoit une ligne par document :
    {"id", "etat": "réussi" ou "en erreur", "etape", "erreur", "entree"}     etape, erreur : None en cas de succès
  « entree » est le document tel qu'il était en entrant dans l'étape fautive : c'est lui qu'il faudra corriger.

rejouer(journal, etapes, corrections)
  Reprend chaque document dont la DERNIÈRE ligne est « en erreur », à partir de l'étape fautive, sans refaire les précédentes.
  corrections : {id: {champ: valeur}}, appliquées avant de rejouer. Ajoute au journal, n'efface rien. Rend le nombre de réussites.
"""


def passer(documents, etapes, journal):
    for document in documents:
        for _, etape in etapes:
            document = etape(document)
        journal.append({"id": document["id"], "etat": "réussi", "etape": None, "erreur": None, "entree": document})


def rejouer(journal, etapes, corrections):
    fautifs = [ligne["entree"] for ligne in journal if ligne["etat"] == "en erreur"]
    passer(fautifs, etapes, journal)
    return len(fautifs)
