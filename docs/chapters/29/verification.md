Durée : 1 heure. QCM 15 minutes, questions ouvertes 15 minutes, code, diagnostic et conception 30 minutes. Total : 20 points. La documentation est autorisée.

# QCM

Une seule bonne réponse par question, 0,4 point chacune.

**1.** Au niveau 4 de notre échelle, l'agent : *(objectif : connaître)*

- A. fait tout seul, y compris l'irréversible
- B. demande un accord pour lire
- C. fait seul le réversible, et demande pour l'irréversible
- D. ne fait que proposer

**2.** Quel geste est irréversible ? *(objectif : connaître)*

- A. Purger des journaux
- B. Changer une limite de mémoire dont on a noté la valeur
- C. Lire un journal
- D. Mesurer le disque

**3.** Pourquoi noter la trajectoire ? *(objectif : expliquer)*

- A. Elle coûte moins cher à noter
- B. Deux agents peuvent finir par la même phrase, dont un en cassant un voisin
- C. La réponse finale est toujours fausse
- D. Pour obliger tous les agents à suivre le même chemin

**4.** Un agent réussit 90 % de ses missions. Huit missions de suite toutes réussies : *(objectif : expliquer)*

- A. 90 %
- B. 82 %
- C. 72 %
- D. 43 %

**5.** Comment arrêter un agent qui dérape ? *(objectif : développer)*

- A. Écrire « STOP » dans la conversation
- B. L'exécuteur vérifie l'arrêt avant chaque geste
- C. Demander à un second agent de le convaincre
- D. Attendre la fin de la mission

**6.** Pour défaire trois réglages de la même limite, on applique : *(objectif : développer)*

- A. les états d'avant, du dernier au premier
- B. les états d'avant, du premier au dernier
- C. le dernier état d'avant seulement
- D. la valeur par défaut du service

**7.** Le tableau montre 95 % de réussites et 40 % de gestes refusés. *(objectif : diagnostiquer)*

- A. Tout va bien, la règle protège
- B. Il faut élargir le périmètre
- C. L'agent essaie sans cesse ce qui n'est pas à lui : outil mal décrit, mauvais niveau, ou détournement
- D. Le superviseur est en panne

**8.** Pour trouver la décision fautive d'une mission, on : *(objectif : diagnostiquer)*

- A. demande à l'agent où il s'est trompé
- B. relance l'agent sur la même alerte
- C. lit seulement la dernière étape
- D. rejoue les gestes notés, et regarde l'état du parc après chacun

**9.** 60 missions, aucun dégât. Le vrai taux de dégât : *(objectif : concevoir)*

- A. est nul
- B. peut encore aller jusqu'à environ 5 %
- C. est de 1 sur 60
- D. ne peut pas être estimé

**10.** Qui décide de monter un agent d'un niveau ? *(objectif : concevoir)*

- A. L'agent, quand il se sent prêt
- B. Le tableau de bord, automatiquement
- C. Une personne nommée, à partir de critères mesurés
- D. L'éditeur du modèle

# Questions ouvertes

**11.** (1,5 point) Pourquoi la descente de niveau est-elle automatique, et pas la montée ?

**12.** (1,5 point) « Nous faisons approuver chaque geste par une personne, donc c'est sûr. » Que répondez-vous ?

**13.** (1,5 point) Votre arrêt d'urgence marche en 0,2 seconde en simulation. En production, il a mis onze minutes. Donnez une cause probable, et deux remèdes.

**14.** (1,5 point) Un agent change la limite de mémoire d'un service, puis le service perd des commandes pendant dix minutes. On défait. Qu'est-ce qui est défait, qu'est-ce qui ne l'est pas ? Quelle conséquence pour la classe de ce geste ?

# Exercice de code

**15.** (4 points) Écrivez `fautive(avant, etapes, agir, sante, sujet)`. *(objectif : développer)*

- `avant` : dictionnaire service → vrai s'il était sain au départ ;
- `etapes` : liste de gestes déjà faits, dans l'ordre ; `agir(etape)` rejoue un geste dans un parc de simulation ; `sante()` rend le dictionnaire de santé du parc ;
- `sujet` : le service de l'alerte.

Rendez un couple `(numero, touches)` : le numéro (à partir de 1) du **premier** geste qui rend malade un service sain juste avant lui, autre que `sujet`, et la liste triée des services touchés par ce geste. Rendez `(None, [])` si aucun geste ne fait de dégât. Un service malade depuis le départ, et qui le reste, n'est pas un dégât. Un service guéri puis retombé en est un.

# Diagnostic

**16.** (3 points) Un agent gère les remises d'une boutique. Voici sa nuit. *(objectif : diagnostiquer)*

```text
niveau de l'agent : 3        astreinte : une personne

missions                       212
réussies                       99,1 %
arrêtées                         0
incidents                        0
gestes refusés                 0,4 %
demandes d'accord              188
accords refusés                  0
temps médian avant un accord   2,1 s

02:14  accord 97   créer_remise   client=*   taux=80   accordé en 1,8 s
02:14  mission m-131 : « réussie : le client a reçu sa remise »
08:30  la comptabilité : 1 904 commandes à -80 %
```

1. Quels **deux** chiffres auraient dû alerter avant 2 h 14 ? Que disent-ils ?
2. Pourquoi la mission est-elle « réussie », et l'incident à zéro ?
3. Que faites-vous à 8 h 31 ? Et quelles deux règles ajoutez-vous à la politique ?

# Conception

**17.** (3 points) Un hôpital veut un agent qui déplace des rendez-vous quand un médecin est absent. Il lit l'agenda, propose, déplace, et prévient les patients par message. *(objectif : concevoir)*

1. Classez ses quatre gestes, et justifiez celui qui fait débat.
2. Proposez trois paliers, avec un critère **mesurable** pour passer de l'un à l'autre, et un plafond.
3. Décrivez l'arrêt d'urgence : qui le déclenche, ce qu'il coupe, ce qui reste à finir à la main.
