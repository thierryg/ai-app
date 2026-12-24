"""Pourquoi un agent seul coûte plus cher que ce qu'il lit : à chaque tour, il relit tout."""
JOURNAL, CONSIGNE, REPONSE, RAPPORT = 1_100, 400, 80, 30         # en jetons, ordres de grandeur du TP


def un_appel(journaux):
    """Aucun agent : tout dans une seule demande."""
    demande = CONSIGNE + journaux * JOURNAL
    return demande + REPONSE, demande


def agent_seul(journaux):
    """Il lit un journal par tour, puis conclut. Rend (jetons, taille de la dernière demande)."""
    total, conversation = 0, CONSIGNE
    for _ in range(journaux):
        total += conversation + REPONSE
        conversation += REPONSE + JOURNAL                        # Le journal reste dans la conversation jusqu'à la fin.
    return total + conversation + REPONSE, conversation


def equipe(journaux):
    """Un lecteur par journal, puis un superviseur qui ne voit que les rapports."""
    lecteur = CONSIGNE + JOURNAL + REPONSE
    return journaux * lecteur + CONSIGNE + journaux * RAPPORT + REPONSE, CONSIGNE + JOURNAL


print("jetons facturés (plus grande demande)")
print("journaux |       un seul appel |          agent seul |              équipe")
for n in (1, 6, 12, 24):
    print(f"{n:>8} |" + " |".join(f"{f'{total} ({pic})':>20}" for total, pic in (un_appel(n), agent_seul(n), equipe(n))))
