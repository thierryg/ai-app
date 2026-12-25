def etiquette(client):
    nom = client["nom"].strip().title()
    ville = client["ville"].strip().title()
    return f"{nom}, {ville}"
