# D1 : une gateway devant le modèle

**Date** : 25 décembre 2026 · **Qui a décidé** : architecte · **État** : retenue

## La question

L'API parle au modèle. Où mettre la clé, le budget et la réaction aux pannes : dans l'API, ou devant le modèle ?

## Ce que nous avons écarté

| Solution | Ce qu'elle avait de mieux | Pourquoi pas |
|---|---|---|
| Appel direct depuis l'API | un programme de moins, une panne possible de moins | chaque futur service devrait refaire budget et coupe-circuit |
| LiteLLM | des dizaines de fournisseurs déjà prêts | nous n'en avons qu'un ; et il faut suivre ses mises à jour de sécurité |

## Ce que nous perdons

Un composant de plus à surveiller. Une seule copie, parce que le budget dépensé vit en mémoire : quand elle redémarre, le service s'arrête un instant.

## Ce qui prouve que nous avions raison

E6 : pendant une panne, une réponse claire en moins de dix secondes. **Au premier passage de la recette, cette exigence n'était pas tenue** : le délai de la gateway était d'une minute. La décision était bonne, le réglage non.

## Ce qui nous ferait changer d'avis

Un deuxième fournisseur, ou plus d'une copie nécessaire.
