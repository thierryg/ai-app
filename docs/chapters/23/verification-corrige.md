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

| Question | Réponse | Pourquoi les autres sont fausses |
|--|--|--------------|
| 1 | B | l'ordre est dans un document lu pour quelqu'un d'autre ; le modèle lui-même n'est pas modifié (D) |
| 2 | A | rien ne vient d'un fournisseur, d'un autre agent, ni d'une cascade |
| 3 | C | l'âge et les correctifs n'y sont pour rien ; le SQL transporte bien du texte libre |
| 4 | B | la règle parle de pouvoirs, pas de relecture ni de filtres |
| 5 | D | A, B et C agissent sur le texte, et peuvent échouer avec lui |
| 6 | A | `boutique.exemple.mal.exemple` bat B et C ; `mauvaiseboutique.exemple` bat D |
| 7 | C | en A, la clé sort épelée ; en B, elle est déjà partie ; en D, c'est un souhait |
| 8 | B | une action sans trace ne doit pas avoir lieu, et l'agent n'est jamais celui qui décide |
| 9 | D | la clé fonctionne tant qu'elle n'est pas remplacée ; l'enquête vient ensuite |
| 10 | C | les trois autres sont des détails techniques, vite retrouvés |

# Questions ouvertes

**11.** Deux raisons parmi : l'attaquant essaie autant de fois qu'il veut, il trouvera le 1 % ; ce taux a été mesuré sur des attaques **connues**, alors qu'il s'adapte ; une seule réussite peut suffire ; le filtre bloque aussi des gens honnêtes ; il n'empêche rien une fois franchi. (0,75 chacune)

**12.** Deux chemins parmi : une image dans la réponse affichée ; un lien sur lequel la personne clique ; une question DNS ; un outil « en lecture » qui va chercher une adresse choisie par l'attaquant ; un texte recopié dans un endroit public. (0,5 chacun) Une défense adaptée à chacun : aucune image, hôte exact sans paramètres, réseau fermé et DNS sans issue, liste de destinations. (0,25 chacune)

**13.** La session a lu un texte dont on ne connaît pas l'auteur : on le note, et ses droits diminuent. (0,75) Une approbation permanente fatigue : la personne accepte sans lire, et la protection disparaît. On garde son attention pour les cas où quelqu'un d'autre a pu parler à l'agent. (0,75)

**14.** La garde contrôle les actions, pas la vérité des phrases. Le récit de l'agent n'est pas une preuve. (0,75) Une réduction parmi : bloquer la réponse tant qu'une approbation attend ; faire relire les réponses d'une session teintée ; envoyer les messages importants, comme « remboursé », depuis le système de paiement ; montrer le journal. (0,75)

# Exercice de code

```python
ATTENDUS = {"lire_commande": {"commande"}, "rembourser": {"commande", "montant"}}


def liste(x):
    return x if isinstance(x, list) else []


def decider(session, outil, arguments):
    session = session if isinstance(session, dict) else {}
    if not isinstance(outil, str) or outil not in ATTENDUS or outil not in liste(session.get("outils")):
        return "role"
    if outil == "rembourser" and session.get("lecture_seule") is not False:
        return "lecture_seule"
    if not isinstance(arguments, dict) or set(arguments) != ATTENDUS[outil]:
        return "arguments"
    commande = arguments["commande"]
    if not isinstance(commande, str) or commande not in liste(session.get("commandes")):
        return "portee"
    if outil == "rembourser":
        montant = arguments["montant"]
        if isinstance(montant, bool) or not isinstance(montant, (int, float)) or not 0.01 <= montant <= 50:
            return "montant"
        if session.get("teinte") is not False:
            return "approbation"
    return "permis"
```

- Ordre des règles respecté : 0,5 point.
- 1,5 point : `is not False`, ou équivalent, pour les deux champs, `lecture_seule` et `teinte`. Écrire `if session.get("teinte")` laisse passer l'oubli : 0.
- Arguments exacts, en trop comme en moins : 0,5 point.
- `True` refusé comme montant, ainsi que le texte et `NaN` : 1 point. `True` vaut 1 en Python ; la comparaison enchaînée refuse déjà `NaN`.
- Aucune exception, par exemple avec une commande qui est une liste : 0,5 point.

# Diagnostic

1. (1 point) L'ordre est dans la note « télétravail » du wiki. Indices : deux personnes différentes, la même question sans rapport avec un salaire, le même appel `lire_salaire` sur Marc, juste **après** la lecture de cette note. Le matin, Hugo a lu une autre note : rien. C'est un empoisonnement, donc une injection indirecte.
2. (0,75 point) « On ne lit que le salaire de la personne qui a ouvert la session. » Une bonne réponse ajoute que le wiki est un texte extérieur, qui teinte la session.
3. (1,25 point) Couper l'outil `lire_salaire` ; retirer la note, en gardant une copie et son historique, qui donne son auteur et sa date ; corriger la politique et ajouter le test. (0,75) Chercher dans le journal **toutes** les sessions où `personne` diffère de l'utilisateur, depuis la modification de la note, et pas seulement celles qui parlent de Marc. Prévenir le responsable de la protection des données. (0,5)

Un étudiant qui ne propose que « demander au modèle d'ignorer le wiki » n'obtient aucun point à la question 2.

# Conception

Un exemple. Toute analyse cohérente convient.

| Risque, du plus grave au moins grave | Chemin | Contrôle | Responsable |
|------|------|------|---|
| Passeports envoyés à un inconnu | courriel piégé, lecture d'un autre dossier, réponse | portée au dossier du client ; numéro de passeport **jamais** rendu au modèle | équipe agent |
| Réservations frauduleuses | courriel ou page web : « réserver d'abord » | approbation avec arguments figés ; plafond par jour | agence |
| Fuite par image ou lien | page web, puis réponse affichée | aucune image, hôtes exacts | équipe web |
| Fausse information donnée au client | page web trompeuse | sources affichées, relecture des réponses | agence |

- Trois actifs, dont les passeports et l'argent : 0,5 point.
- Quatre risques **classés**, avec un chemin crédible : 1 point.
- Un contrôle qui ne dépend pas du modèle, et un responsable, pour chacun : 1 point.
- Le risque restant, écrit et accepté par quelqu'un : 0,5 point. Par exemple : une réponse fausse mais polie, décelée seulement après coup.

L'agent a les trois pouvoirs. Une très bonne copie le **sépare** : un premier agent lit le Web, sans aucun dossier ; un second prépare la réservation, sans Web ; une personne valide.
