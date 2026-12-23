"""À vous : cette version garde la fin du journal. Elle peut perdre un sujet entier sans le dire."""


def compresser(journal, budget, compter):
    texte = "\n".join(f"{sujet} : {valeur}" for sujet, valeur in journal)
    return texte[-budget:].split("\n"), []
