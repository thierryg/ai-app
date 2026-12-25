# Retour d'expérience : une base muette, et trente secondes sans réponse

> Défaut trouvé le 25 décembre 2026 par la recette, avant toute mise en service. Aucun utilisateur touché.

## En trois lignes

Quand la base est arrêtée, l'API coupait la connexion sans un mot. Quand elle est gelée, l'utilisateur attendait plus de trente secondes, puis rien. L'API savait pourtant dire « 503, réessayez » pour le modèle.

## Le déroulé

| Étape | Fait observé | D'où on le sait |
|---|---|---|
| 1 | base arrêtée : aucune réponse, en moins d'un dixième de seconde | sortie de `passer.py`, `incident/journal-1.txt` |
| 2 | base gelée : aucune réponse après 30 secondes, le délai de notre client | même sortie |
| 3 | l'API traduit `ModeleIndisponible` en 503, mais aucune erreur de la base | lecture de `assistant/web.py` |
| 4 | après correction : 503 en 0,0 s et en 5,0 s | `incident/journal-2.txt` |

## La cause, et ce qui l'a laissée passer

**La cause** : l'erreur de la base traversait tout le programme sans être traduite. Et une base gelée ne refuse rien : elle garde la connexion ouverte, et se tait. Aucun délai n'était prévu pour ce cas.

**Ce qui l'a laissée passer** : tous nos tests utilisaient un stockage en mémoire, qui ne tombe jamais en panne. La panne du modèle, elle, avait son test depuis le chapitre 02.

## Ce qui a bien marché

`/pret` répondait déjà 503 quand la base était arrêtée. Dans le cluster du chapitre 25, le pod aurait cessé de recevoir des demandes.

## Ce que nous changeons

| Changement | Test qui échouait avant, et passe après |
|---|---|
| Une erreur du domaine, `StockageIndisponible`, traduite en 503 | `fil-rouge/api/test_stockage.py` |
| Cinq secondes au plus par opération, même si la base se tait | la recette, panne « base gelée » |

**Ce qui reste.** Si la base tombe **pendant** que le modèle répond, la réponse est perdue et la clé d'idempotence reste « en cours ». Le client qui réessaie reçoit 409 tant que l'échange n'est pas oublié. À vous.
