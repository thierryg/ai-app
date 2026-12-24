# Barème

| Partie | Points |
|------------|------|
| QCM, 10 × 0,4 | 4 |
| Questions ouvertes | 6 |
| Exercice de code | 4 |
| Diagnostic | 3 |
| Conception | 3 |
| **Total** | **20** |

# QCM

| Question | Réponse | Pourquoi les autres sont fausses |
|----|----|------------------|
| 1 | B | A juge les passages. C transmet la section entière. D fusionne les mots et le sens. |
| 2 | C | B décrit plutôt Self-RAG, qui entraîne le modèle. A et D n'ont pas de rapport. |
| 3 | A | Le passage est arrivé : corpus, découpage et recherche ont fait leur travail. |
| 4 | D | A est faux pour une phrase. B et C n'existent pas. |
| 5 | B | L'extrait peut exister et ne pas répondre à la question, ou venir d'un document périmé. |
| 6 | C | A et B travaillent sur ce que la recherche a trouvé : ici, elle cherche la mauvaise chose. |
| 7 | A | C'est elle qui sépare la recherche de la génération. Le reste vient après. |
| 8 | B | A ajoute du bruit. C ne crée pas l'information absente. D rend l'erreur stable, pas juste. |
| 9 | D | Compter exige de tout lire. Cinquante passages ne le garantissent pas. |
| 10 | C | La taille seule ne justifie rien. Pour une référence, BM25 suffit. |

# Questions ouvertes

**11.** 0,5 point chacun. Vue d'ensemble : RAPTOR, ou les résumés de communautés de GraphRAG. Passage trop court : parent-enfant. Passages hors sujet : CRAG, ou reranking avec un seuil.

**12.** 0,5 point par endroit, test compris. Corpus : l'information est-elle dans les documents ? Découpage : est-elle entière dans un fragment ? Recherche : ce fragment est-il parmi les passages transmis ? Génération : la réponse dit-elle ce que dit le passage ?

**13.** Premier de chaque liste : A, D. Puis deuxième de la première : B. On retient **A, D, B** (0,5 point). Avec « la première liste, puis la seconde », on retient A, B, C : **D** manque, alors qu'il était premier de sa recherche (0,5 point). La seconde information de la question serait perdue.

**14.** 0,75 point chacune, deux parmi : la citation peut être inventée si aucun programme ne la vérifie ; l'extrait peut être vrai sans répondre à la question ; le document cité peut être périmé ; la réponse peut en dire plus que l'extrait.

# Exercice de code

**15.** Une solution :

```python
def lisse(texte):
    return " ".join(texte.casefold().split())

def controler(reponse, passages):
    vraies = []
    for c in reponse["citations"]:
        extrait, n = lisse(c["extrait"]), c["passage"]
        if extrait and 1 <= n <= len(passages) and extrait in lisse(passages[n - 1]):
            vraies.append(c)
    return (reponse["texte"], vraies) if vraies else ("Je n'ai pas trouvé.", [])
```

| Critère | Points |
|--------------|---|
| Recherche dans le passage annoncé, et lui seul | 1,25 |
| Numéro impossible sans erreur, y compris 0 | 1 |
| Extrait vide refusé | 0,75 |
| Casse et espaces neutralisés des deux côtés | 0,5 |
| Aucune citation vraie : réponse remplacée | 0,5 |

Le numéro 0 est un piège : en Python, `passages[-1]` existe, et la citation serait comparée au dernier passage.

# Diagnostic

**16.** Un point par relevé : l'étape 0,5, la preuve et le remède 0,5.

a) Le découpage. Le passage s'arrête avant le délai du SW-4632-C, et le modèle a pris celui de la ligne précédente. Remède : un fragment par ligne du catalogue.

b) La recherche, faute de réécriture. La requête envoyée ne contient ni « délai », ni « alerte ». Remède : réécrire la question avec la conversation.

c) La génération. L'information n'est pas dans le corpus : la recherche a rendu le plus proche voisin. Remède : exiger un extrait qui réponde à la question, permettre « absent », et mesurer sur des questions sans réponse.

# Conception

**17.** Éléments attendus, 0,5 point chacun :

- découpage par article de contrat, avec version et date, recherche hybride et reranking ;
- le tableau des remboursements interrogé comme un tableau, par requête ou par API, pas par le RAG ;
- droits de l'agence tirés du compte, appliqués **dans** la recherche ;
- chaque réponse accompagnée d'extraits vérifiés, avec le lien vers l'article et sa date ;
- un jeu de questions jugées par des conseillers, dont des questions sans réponse, mesuré par étape ;
- un « je n'ai pas trouvé » explicite, avec les passages les plus proches et le service à contacter.
