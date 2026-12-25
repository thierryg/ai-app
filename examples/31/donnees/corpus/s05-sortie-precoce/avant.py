def statut(commande):
    if commande["payee"]:
        if commande["envoyee"]:
            return "en route"
        else:
            return "à préparer"
    else:
        return "en attente"
