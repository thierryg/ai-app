def propre(texte):
    return texte.strip().title()


def etiquette(client):
    return f"{propre(client['nom'])}, {propre(client['ville'])}"
