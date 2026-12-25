"""Les gens se plaignent peu, et jamais au hasard. Que vaut le pourcentage d'avis positifs ?"""
QUESTIONS, FAUSSES = 10_000, 0.20                                  # Une réponse sur cinq est fausse.
AVIS = {"satisfait": 0.03, "fausse, et on le voit": 0.10, "fausse, sans le savoir": 0.03}    # Part des gens qui cliquent.
VISIBLES = 0.30                                                    # Trois fautes sur dix sautent aux yeux.

bons = QUESTIONS * (1 - FAUSSES) * AVIS["satisfait"]
mauvais = QUESTIONS * FAUSSES * VISIBLES * AVIS["fausse, et on le voit"]
trompes = QUESTIONS * FAUSSES * (1 - VISIBLES) * AVIS["fausse, sans le savoir"]
print(f"réponses fausses          : {QUESTIONS * FAUSSES:.0f}")
print(f"avis reçus                : {bons + mauvais + trompes:.0f}, dont {mauvais:.0f} mauvais")
print(f"satisfaction affichée     : {(bons + trompes) / (bons + mauvais + trompes):.0%}")
print(f"pouces levés pour une réponse fausse : {trompes:.0f}")
