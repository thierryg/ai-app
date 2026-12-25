def majeurs(personnes):
    noms = []
    for personne in personnes:
        if personne["age"] >= 18:
            noms.append(personne["nom"])
    return noms
