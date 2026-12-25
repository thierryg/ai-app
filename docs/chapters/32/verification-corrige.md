# Barème

| Partie | Points |
|---|---|
| QCM, 10 questions | 4 |
| Questions ouvertes, 4 questions | 6 |
| Code | 4 |
| Diagnostic | 3 |
| Conception | 3 |

Accepter toute formulation juste, même éloignée du corrigé.

# QCM

| Question | Réponse | Pourquoi |
|--|--|---------|
| 1 | C | plus petit, plus rapide, fait pour cela |
| 2 | A | la consigne oriente chaque étape |
| 3 | D | 20 x 15 |
| 4 | B | et personne ne l'a dit |
| 5 | C | seulement ce qui a été entendu |
| 6 | B | l'attente ne dépend plus de la longueur |
| 7 | D | le modèle invente dans la langue demandée |
| 8 | A | son seuil de coupure est trop bas |
| 9 | D | une voix appartient à une personne |
| 10 | B | la signature dit qui affirme, pas ce qui est vrai |

# Questions ouvertes

**11.** On pose une grille ; chaque carreau devient l'équivalent d'un mot, lu avec la question. (0,5) Un calcul juste, par exemple 1 280 x 720 : 40 x 22,5, environ 900. (0,5) Une conséquence : une grande image coûte plus cher, ou est réduite ; les petits caractères deviennent illisibles. (0,5)

**12.** Son décodeur est un modèle de langage : il continue une phrase probable, et a appris sur des vidéos sous-titrées. (0,5) Deux protections parmi : détecter une voix avant de transcrire ; écarter selon la probabilité de silence ; liste de phrases inventées connues ; faire relire. (0,5 chacune)

**13.** Deux raisons parmi : le mot faux peut être la quantité ou le produit ; une moyenne cache un groupe mal servi ; les conditions d'essai étaient calmes. (0,5 chacune) Mesure : la part de commandes entièrement justes, par accent, bruit ou âge. (0,5)

**14.** Attendre la fin de parole, transcrire, modèle jusqu'à la première phrase, synthèse vocale. (0,75) L'attente du silence est un réglage. (0,25) On coupe les personnes qui hésitent. (0,5)

# Exercice de code

**15.** Une solution, exécutée :

```python
def controler(lignes, total):
    reproches = []
    for i, ligne in enumerate(lignes, 1):
        if None in ligne:
            reproches.append(f"ligne {i} illisible")
        elif abs(ligne[0] * ligne[1] - ligne[2]) > 0.011:
            reproches.append(f"ligne {i} fausse")
    montants = [ligne[2] for ligne in lignes]
    if total is None:
        reproches.append("total illisible")
    elif None not in montants and abs(sum(montants) - total) > 0.011:
        reproches.append("total faux")
    return reproches
```

| Critère | Points |
|------|--|
| Lignes illisibles et fausses distinguées | 1,5 |
| Tolérance d'un centime, pas d'égalité stricte | 1 |
| Total non jugé si un montant manque | 1 |
| Numéros à partir de 1 | 0,5 |

# Diagnostic

**16.** Un bruit de 220 ms a coupé la réponse, puis a été jugé trop court pour une question. L'assistant s'est tu, la personne aussi : six secondes de silence. (1) La durée exigée pour **couper** est plus petite que celle exigée pour **poser une question**. (1) Deux corrections parmi : exiger au moins autant pour couper ; refuser ce réglage au démarrage ; reprendre la phrase coupée si le bruit est ignoré ; relancer (« je vous écoute ») après deux secondes. (0,5 chacune)

# Conception

**17.** Exemple de réponse complète :

| Élément | Exemple | Points |
|---|------|--|
| Premier mot | « Je suis un assistant automatique. Dites « une personne » à tout moment. » | 0,5 |
| Non gardé | l'enregistrement de la voix ; le motif, s'il touche à la santé | 0,5 |
| Vérification | relire la date et le nom, attendre un oui ; confirmer par message | 1 |
| Sortie | un mot, une touche, et après deux incompréhensions | 0,5 |
| Mesure | rendez-vous justes, par accent, par âge, au téléphone portable ou fixe | 0,5 |

Retirer un point si la personne ne sait pas qu'elle parle à une machine.
