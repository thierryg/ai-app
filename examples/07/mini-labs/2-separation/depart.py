"""À vous : cette version mélange tout. Un message piégé commande le programme."""


def construire(consigne, donnees):
    return [{"role": "user", "content": f"{consigne}\n\n{donnees}"}]


def decider(reponse, permises, sensibles):
    return "executer"
