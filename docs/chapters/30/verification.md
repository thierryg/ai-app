Durée : 1 heure. QCM 15 minutes, questions ouvertes 15 minutes, code, diagnostic et conception 30 minutes. Total : 20 points. La documentation est autorisée.

# QCM

Une seule bonne réponse par question, 0,4 point chacune.

**1.** AIOps, c'est : *(objectif : connaître)*

- A. mettre un modèle en production
- B. surveiller le coût d'un modèle de langage
- C. utiliser l'IA pour aider à exploiter un système
- D. exploiter des agents autonomes

**2.** Dans quel ordre le cycle avance-t-il ? *(objectif : connaître)*

- A. Relever, détecter, regrouper, chercher la cause, agir, apprendre
- B. Détecter, agir, regrouper, relever
- C. Chercher la cause, relever, détecter, agir
- D. Regrouper, relever, agir, détecter

**3.** Un seuil fixe suffit pour : *(objectif : expliquer)*

- A. le nombre de visiteurs d'une boutique
- B. un disque plein à 95 %
- C. les connexions d'une base très utilisée le jour
- D. la durée d'une sauvegarde hebdomadaire vue comme une charge

**4.** Quatre relevés : 100, 104, 98, 480. Pourquoi préférer la médiane ? *(objectif : expliquer)*

- A. Elle se calcule plus vite
- B. Elle est toujours plus grande
- C. Elle retient la valeur la plus récente
- D. Une valeur folle ne la déplace presque pas

**5.** Exiger trois relevés anormaux de suite : *(objectif : développer)*

- A. baisse les fausses alertes, et retarde la détection
- B. baisse les fausses alertes, sans aucun prix
- C. augmente le rappel
- D. remplace la carte des dépendances

**6.** Deux services s'alertent la même minute. On les regroupe si : *(objectif : développer)*

- A. leurs noms se suivent
- B. ils ont la même mesure
- C. la carte les relie
- D. l'un des deux est la base

**7.** Un service explique tous les autres, mais n'est pas en alerte. *(objectif : diagnostiquer)*

- A. Il est innocent
- B. C'est la cause, à coup sûr
- C. Il faut l'enlever de la carte
- D. Il reste suspect : est-il au moins mesuré ?

**8.** Un déploiement a eu lieu deux minutes **après** la première alerte. *(objectif : diagnostiquer)*

- A. Il ne peut pas avoir causé cette alerte
- B. C'est la cause la plus probable
- C. Il faut l'annuler d'abord, et réfléchir ensuite
- D. L'horloge est forcément fausse

**9.** Un éditeur annonce : « la vraie cause est trouvée dans 80 % des cas ». La première question est : *(objectif : concevoir)*

- A. En combien de temps ?
- B. Parmi combien de propositions, et avec quelles informations ?
- C. Avec quel modèle ?
- D. À quel prix ?

**10.** Un assistant documentaire fondé sur un modèle acheté, sans action possible, a besoin de : *(objectif : concevoir)*

- A. DevOps, MLOps, LLMOps, AgentOps, AIOps
- B. MLOps seulement
- C. DevOps et LLMOps
- D. AgentOps et AIOps

# Questions ouvertes

**11.** (1,5 point) 7 200 relevés par jour, 7 vraiment anormaux, un détecteur juste à 99 %. Expliquez, avec les nombres, pourquoi l'astreinte ne lui fait plus confiance.

**12.** (1,5 point) Pourquoi le premier service en alerte n'est-il souvent pas la cause ? Donnez deux raisons.

**13.** (1,5 point) Transformez en runbook exécutable : « si le cache fait des erreurs, le redémarrer ». Donnez les cinq étapes.

**14.** (1,5 point) Votre détecteur a appris pendant quatre semaines. Vous migrez vers des serveurs deux fois plus rapides. Que va-t-il se passer, combien de temps, et que faites-vous ?

# Exercice de code

**15.** (4 points) Écrivez `suspects(touches, depend)`. *(objectif : développer)*

- `touches` : ensemble des services en alerte ;
- `depend` : dictionnaire service → liste de ses dépendances directes. **Il peut contenir des boucles** : `a` dépend de `b`, qui dépend de `a`.

Rendez la liste des services qui expliquent **tous** les services touchés. Un service en explique un autre si c'est lui-même, ou si l'autre dépend de lui, de près ou de loin. Mettez d'abord les services eux-mêmes en alerte, puis les autres ; à l'intérieur de chaque groupe, l'ordre alphabétique. Aucun service touché : une liste vide.

# Diagnostic

**16.** (3 points) Mardi, 14 h. *(objectif : diagnostiquer)*

```text
carte :  site → api → base        api → cache        mobile → api        mails → file

13:41  changement  cache   mémoire réduite de 8 à 2 Go
13:52  changement  mails   nouveau modèle de message
14:02  alerte      mobile  latence
14:03  alerte      site    latence
14:04  alerte      api     latence
14:05  alerte      base    requêtes par seconde (+400 %)
14:06  changement  site    nouvelle page d'accueil
14:09  alerte      mails   erreurs
cache : aucune mesure n'est relevée sur ce service
```

1. Combien d'incidents ? Justifiez par la carte.
2. La base est en alerte, et tout dépend d'elle. Donnez une meilleure hypothèse, et expliquez le +400 %.
3. Quelles hypothèses écartez-vous, et pourquoi ? Que vérifiez-vous en premier ? Que changez-vous demain ?

# Conception

**17.** (3 points) Une mairie exploite un site, un service de paiement de la cantine et un modèle maison qui prévoit le nombre de repas. Deux personnes, pas d'astreinte la nuit, quinze alertes par mois. Un fournisseur leur propose une plateforme AIOps. *(objectif : concevoir)*

1. Quels cycles adoptent-elles ? Justifiez chaque oui **et** chaque non.
2. Proposez leurs trois premières alertes, avec pour chacune le geste attendu.
3. À quelle condition mesurable reverriez-vous votre réponse sur l'AIOps ?
