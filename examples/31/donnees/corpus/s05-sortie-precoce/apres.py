def statut(commande):
    if not commande["payee"]:
        return "en attente"
    if commande["envoyee"]:
        return "en route"
    return "à préparer"
