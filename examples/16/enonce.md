# Contexte

L'équipe d'exploitation veut donner l'état de ses services à tous ses assistants : éditeur, agent, application de bureau. Un seul programme doit suffire. Il lira des états et des journaux, et pourra redémarrer un service, avec l'accord d'une personne.

# Objectifs

- Lire et envoyer des messages MCP sans bibliothèque.
- Écrire un serveur pour deux transports, avec une seule logique.
- Écrire un client qui comprend deux époques du protocole.
- Vérifier un jeton, ses droits, et tenir un journal d'audit.
- Placer une passerelle devant plusieurs serveurs.

# Prérequis

- HTTP, JSON et idempotence (chapitre 02).
- Contrat d'outil et boucle d'appel (chapitre 08).
- Mini-labs du chapitre 16 terminés.
- Aucun modèle n'est nécessaire pour les tests.

# Architecture de départ

- `examples/16/tests/test_serveur.py` : 24 comportements, identiques pour les sept langages.
- `examples/16/tests/schema-2026-07-28.json` : le schéma officiel. Chaque réponse est comparée à lui.
- `examples/16/donnees` : trois services et deux journaux.
- `examples/16/interop/client_officiel.py` : le SDK officiel, comme client.
- Votre travail : `examples/16/travail/<langage>/`, avec un `Makefile` et les cibles `construire`, `commande` et `executer`.

# Contrat d'entrée et de sortie

Sans argument, le programme lit une ligne JSON sur l'entrée et rend une ligne sur la sortie. Avec `http PORT`, il écoute sur `/mcp`.

| Élément | Droit | Comportement |
|------|---|-------------|
| `etat_service` | `lire` | rend « orion : arrêté ». Service inconnu : `isError`, avec la liste |
| `redemarrer_service` | `agir` | pose une question, puis ajoute une ligne à `actions.jsonl` |
| `journal:///<nom>.log` | `lire` | les 4 000 derniers octets, sans ligne coupée |

| Variable | Rôle |
|------|----------|
| `DONNEES` | dossier des services et des journaux |
| `DROITS` | droits en `stdio`, `lire` par défaut |
| `SECRET_ETAT`, `DUREE_ETAT` | clé et durée de l'enveloppe `requestState` |
| `SECRET_JETONS`, `EMETTEUR`, `RESSOURCE` | clé, `iss` et `aud` attendus |
| `ORIGINES` | origines de navigateur admises |

Les jetons et l'enveloppe sont des JWT signés en HS256.

**Règles à respecter.**

- Une demande sans version, ou d'une autre version, reçoit l'erreur prévue par la spécification.
- Les en-têtes `Mcp-Method`, `Mcp-Name` et `MCP-Protocol-Version` sont comparés au corps.
- Le même accord, rejoué, ne redémarre rien une seconde fois.
- Chaque demande laisse une ligne d'audit sur `stderr` : qui, quoi, verdict.

# Travail demandé

## Découverte

**45 minutes : inspecter un serveur existant.**

1. Lancez `solution/python3/serveur.py` à la main, avec `DONNEES`. Tapez une demande `server/discover`, puis `tools/list`.
2. Classez ce que vous voyez : outil, ressource, prompt.
3. Envoyez trois demandes fausses. Pour chacune : erreur de protocole ou d'outil ?
4. Ouvrez le même serveur dans MCP Inspector, si votre salle a le réseau. Retrouvez vos messages.

## Application

**45 minutes : serveur minimal en `stdio`.** `server/discover`, `tools/list`, `etat_service`, puis les ressources. Aucun journal sur la sortie standard.

**45 minutes : transport HTTP et en-têtes requis.** Un `POST`, un statut, une réponse. Puis la comparaison des en-têtes, `Origin`, les tailles, et les méthodes refusées.

**45 minutes : client et négociation de version.** Dans `examples/16/travail/client`. Essayez d'abord la version récente. Sur quels refus avez-vous le droit de vous replier ? Comparez avec `workflows/passerelle/client.py`.

**30 minutes : autorisation et journal d'audit.** Les six questions du mini-lab 3, puis les droits par outil, puis l'accord et son enveloppe signée.

## Approfondissement

**30 minutes : une passerelle devant plusieurs serveurs.** Lisez `workflows/passerelle/passerelle.py`. Ajoutez un troisième site. Changez ensuite un mot dans la description d'un de ses outils : que voit l'assistant ? Que faut-il faire pour le revoir ?

# Critères de réussite

- Les 24 tests communs passent.
- Le client officiel lit un état et redémarre un service avec votre serveur.
- Un accord donné pour un service ne sert pas pour un autre.
- Vous savez remplir la fiche « Exposer un service » du cours pour votre serveur.

# Commande de test

```bash
python3 scripts/tester_exemples.py --chapitre 16 --langage python3
```

Un seul test, pendant la mise au point :

```bash
SOLUTION=$PWD/examples/16/travail/python3 python3 examples/16/tests/test_serveur.py -k jeton
```

# Durée par étape

Quatre heures. Si le temps manque, gardez la découverte, `stdio` et l'autorisation.

| Étape | Durée |
|--------------|-----|
| Découverte | 45 min |
| Serveur `stdio` | 45 min |
| Transport HTTP | 45 min |
| Client et versions | 45 min |
| Autorisation et audit | 30 min |
| Approfondissement | 30 min |

# Indices

::: {.indice titre="1, le client attend sans fin en stdio"}
La sortie d'un programme est mise en tampon quand elle n'est pas un terminal. Videz-la après chaque ligne.
:::

::: {.indice titre="2, le schéma refuse votre erreur"}
Si le numéro de la demande est illisible, n'écrivez pas `"id": null`. Omettez le champ.
:::

::: {.indice titre="3, le compte des octets est faux"}
`Content-Length` compte des octets, pas des caractères. « arrêté » en occupe huit.
:::

::: {.indice titre="4, l'accord passe pour un autre service"}
Que contient votre enveloppe ? Il y faut la personne, le service, l'heure limite et un numéro unique.
:::
