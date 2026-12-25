def majeurs(personnes):
    return [personne["nom"] for personne in personnes if personne["age"] >= 18]
