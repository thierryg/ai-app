assert str(chemin("/srv/pieces", "facture.pdf")) == "/srv/pieces/facture.pdf"
try:
    chemin("/srv/pieces", "../../etc/passwd")
except PermissionError:
    pass
else:
    raise AssertionError("un fichier hors du dossier est accessible")
