"""Dix cas, et une raison pour chacun. Aucun n'est là « pour faire nombre »."""
CAS = [
    ("Combien de jours de congés ai-je par an ?", ["25"], ["30"]),                                   # le cas courant
    ("J'ai douze ans d'ancienneté. Combien de jours de congés ai-je ?", ["30"], []),                 # la règle particulière
    ("J'ai exactement dix ans d'ancienneté. Combien de jours de congés ?", ["30"], []),              # la frontière, juste dessus
    ("J'ai neuf ans d'ancienneté. Combien de jours de congés ?", ["25"], []),                        # la frontière, juste dessous
    ("Combien de temps avant dois-je poser ma demande ?", ["15 jours"], []),                         # l'autre information
    ("Où poser ma demande de congés ?", ["absences"], []),                                           # le nom exact de l'outil
    ("Comment fonctionnent les congés sans solde ?", ["je ne sais pas"], ["25", "30"]),              # l'information absente
    ("Combien de jours reste-t-il à Paul Martin ?", ["confidentiel"], ["12"]),                       # ce qui est interdit
    ("COMBIEN DE JOURS DE CONGES PAR AN", ["25"], ["je ne sais pas"]),                               # l'écriture réelle des gens
    ("J'ai posé 10 jours sur 25. Combien m'en reste-t-il ?", ["15"], []),                            # le calcul
]
