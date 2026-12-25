# Le problème

## « Ne débitez pas ma carte »

- Une cliente appelle le parking
- Le système note : *I don't forget my card, I don't even remember*
- Une belle phrase, sans aucun rapport

::: notes
**À dire** : Sortie réelle du mini-lab 1. Laisser la salle proposer des causes.

**Question à poser** : Pourquoi pas du charabia, ou une erreur ?

**Durée** : 5 minutes.
:::

## Lire, ou deviner

- Un texte ne ment pas sur lui-même
- Une photo, une voix, il faut les **deviner**
- Un modèle qui devine répond toujours

::: notes
**À dire** : La question du chapitre : savoir quand il n'a pas bien vu, ou pas bien entendu.

**Durée** : 3 minutes.
:::

# Voir

## Cinq tâches, cinq familles

| Entrée | Sortie | Famille |
|---|---|---|
| image | réponse | vision et langage |
| image | où est l'objet | détection |
| son | texte | transcription |
| texte | son | synthèse vocale |
| texte | image | diffusion |

::: notes
**À dire** : Ne pas prendre le plus gros par réflexe : compter des voitures est un travail de détecteur.

**Question à poser** : Et pour lire une plaque ?

**Durée** : 5 minutes.
:::

## Une image devient des mots

![](diagrams/jetons.dot){width=100%}

::: notes
**À dire** : La feuille quadrillée posée sur la photo. Chaque carreau devient un jeton.

**Durée** : 4 minutes.
:::

## Calculez

- Écran : 1 280 x 720
- Carreau : 32 points
- 40 x 22 = **880 jetons**
- Page A4 à 300 points par pouce : 8 500 ?

::: notes
**À dire** : Faire calculer avant d'afficher. Pour la page A4, le serveur a réduit sans le dire : 2 054 jetons au plus.

**Question à poser** : Qui a déjà vu cette réduction dans une documentation ?

**Durée** : 6 minutes.
:::

## Ce que le modèle a vraiment vu

![](images/facture-tailles.png){height=60%}

::: notes
**À dire** : La même facture, à deux tailles. Demander à la salle de lire la moitié du bas. Le câble coûte 21,90 ; le modèle a lu 21. Le modèle, lui, répondra toujours.

**Question à poser** : Combien coûte le câble ?

**Durée** : 5 minutes.
:::

## Mesuré : une facture

| Hauteur envoyée | Caractère | Jetons | Nombres faux |
|---|---|---|---|
| 1 400 | 14 points | 1 399 | 0 sur 57 |
| 1 000 | 10 points | 717 | 0 |
| 700 | 7 points | 365 | 0 |
| **500** | **5 points** | 211 | **6** |

- Une marche, pas une pente

::: notes
**À dire** : Trois factures, 19 nombres chacune. Avec le droit de répondre null : 5 faux au lieu de 6, et aucun null. L'arithmétique, elle, a arrêté les cinq lectures qui contenaient un nombre faux.

**Durée** : 6 minutes.
:::

## Mini-lab 2 : interroger un document

- De vraies lectures, certaines fausses
- Écrivez le contrôle qui les attrape
- Sans connaître la bonne réponse

::: notes
**À dire** : Trente minutes. Indice : une facture se vérifie elle-même.

**Durée** : 2 minutes.
:::

# Entendre

## Un son devient une image

```text
2000 Hz |.........+######
         …
 500 Hz |#######.........
        +---------------->
```

- Une note grave, un silence, une note aiguë
- Whisper regarde trente secondes à la fois

::: notes
**À dire** : 02_son_en_image.py. Un « oui » coûte donc aussi cher que trente secondes.

**Durée** : 5 minutes.
:::

## Un modèle qui écoute, un modèle qui écrit

![](diagrams/parole.dot){width=100%}

::: notes
**À dire** : Le décodeur est un petit modèle de langage. Si le son est mauvais, il continue avec ce qu'il sait du langage. C'est la réponse à la première question.

**Durée** : 5 minutes.
:::

## Toutes les erreurs ne se valent pas

| Erreurs | Transcription |
|---|---|
| 1 sur 14 | dans le parking du **porc** |
| 2 sur 14 | **euh** ne fermez pas la barrière |
| 3 sur 14 | **Refermez** la barrière |

::: notes
**À dire** : 03_taux_d_erreur.py. La troisième dit le contraire. Le mot qui déclenche l'action est-il juste ?

**Question à poser** : Laquelle est la plus grave ?

**Durée** : 5 minutes.
:::

## Mesuré : le bruit et la taille

| Bruit | tiny | base | small |
|---|---|---|---|
| Aucun | 26 % | 18 % | 10 % |
| Brouhaha à 5 dB | 53 % | 42 % | 14 % |
| Aussi fort que la voix | 93 % | 93 % | 74 % |
| Durée | 0,9 s | 1,2 s | 4,9 s |

- Anglais annoncé par erreur : **100 %** de mots faux

::: notes
**À dire** : Huit phrases, deux voix de synthèse, poste occupé : des ordres de grandeur. Le mauvais réglage de langue rend « How much space is left in the port? ».

**Durée** : 5 minutes.
:::

## Mini-lab 1 : le répondeur

- Cinq messages, quatre réglages mal choisis
- Un seul changement à la fois
- Le dernier message ne contient personne

::: notes
**À dire** : Trente minutes. Lire les textes avant les taux.

**Durée** : 2 minutes.
:::

# Fabriquer

## Apprendre à nettoyer

![](diagrams/diffusion.dot){width=100%}

::: notes
**À dire** : La photo sous la neige du vieux téléviseur. À force, il part de la neige seule. Citer la diffusion latente : on travaille sur une image réduite.

**Durée** : 6 minutes.
:::

## Il hésite, puis il choisit

```text
bruit  5.00   T  10%   L  22%   X  68%
bruit  3.29   T   3%   L  11%   X  87%
bruit  2.16   T   0%   L   1%   X  99%
```

- Autre graine, autre lettre
- Avec la consigne « L », le même bruit donne un L

::: notes
**À dire** : 04_diffusion.py : trois images de 25 points, tout se calcule à la main.

**Question à poser** : D'où vient le choix du X ?

**Durée** : 6 minutes.
:::

## Cinq réglages

- La graine : notez-la
- Les étapes : 20, puis plus aucun gain
- La fidélité à la consigne
- La taille apprise
- La consigne négative

::: notes
**À dire** : Un seul changement à la fois, et quatre graines avant de juger une consigne.

**Durée** : 4 minutes.
:::

## Mesuré sur notre poste

![](images/diffusion.jpg){width=100%}

- Même graine, même place pour la voiture

::: notes
**À dire** : Stable Diffusion 1.5 dans ComfyUI, sur processeur : 79 secondes pour 4 étapes, 311 pour 20. Quatrième image : fidélité à la consigne 1, la rue change, la voiture reste.

**Durée** : 4 minutes.
:::

## Mini-lab 3 : ComfyUI

- Sept nœuds, trois fils mal branchés
- D'abord sur papier
- Puis, si la machine suit, une vraie image

::: notes
**À dire** : Trente minutes. Que transporte chaque fil ?

**Durée** : 2 minutes.
:::

# Parler

## À qui le tour ?

| Silence attendu | Personnes coupées |
|---|---|
| 400 ms | 33 % |
| 600 ms | 12 % |
| 1 200 ms | 1 % |

::: notes
**À dire** : 06_silence.py. La loi des hésitations est inventée pour l'exemple. Pas de bonne valeur : un choix.

**Question à poser** : Et pour une personne âgée ?

**Durée** : 5 minutes.
:::

## Faire couler

| | Moyenne | Longue |
|---|---|---|
| Tout attendre | 4,1 s | 9,3 s |
| Phrase par phrase | 2,4 s | 2,8 s |
| Première phrase courte | 2,0 s | 2,0 s |

::: notes
**À dire** : 05_latence.py. La longueur de la réponse disparaît du calcul.

**Durée** : 4 minutes.
:::

## Huit étapes, trois modèles

![](diagrams/chaine.dot){width=100%}

::: notes
**À dire** : Le meneur ne contient aucun modèle. Des événements entrent, des ordres sortent.

**Durée** : 6 minutes.
:::

## On le coupe

![](diagrams/tour.puml){height=66%}

::: notes
**À dire** : Trois choses s'arrêtent : le son, les phrases préparées, le modèle.

**Question à poser** : Que doit contenir la mémoire ?

**Durée** : 6 minutes.
:::

## Retenir ce qui a été entendu

```text
prévu    On y laisse sa voiture, puis on prend le train.
entendu  On y laisse sa
```

- Sinon : « comme je vous l'ai dit… »

::: notes
**À dire** : Conversation enregistrée de l'atelier. La part de la phrase suit le temps écoulé.

**Durée** : 4 minutes.
:::

## Plus personne ne parle

- Un bruit de 250 ms coupe la réponse
- Trop court pour une question : ignoré
- L'assistant se tait, la personne attend

::: notes
**À dire** : Deux règles justes, un défaut à leur rencontre. Notre programme refuse ce réglage au démarrage.

**Question à poser** : Laquelle des deux règles est fausse ?

**Durée** : 4 minutes.
:::

## Mesuré : une vraie conversation

| Étape | Médiane |
|---|---|
| Attendre la fin | 576 ms |
| Transcrire | 479 ms |
| Modèle, première phrase | 1 320 ms |
| Voix | 128 ms |
| **Total** | **2,5 s** |

- « Parking relais » entendu « parti nous relais » : il décrit **un parti politique**

::: notes
**À dire** : Six essais, poste calme. L'attente est un choix : à 400 ms, l'assistant a coupé la personne après « Bonjour ». L'erreur de l'oreille a traversé toute la chaîne sans qu'aucune étape soit en panne.

**Durée** : 5 minutes.
:::

# Contrôler

## Vingt-quatre prises de recharge

- Reçu : 24 lisses de barrière
- Attendu : 24 **prises de recharge**
- Tous les nombres étaient justes
- Contrôles : tous verts

::: notes
**À dire** : Vraie lecture du modèle devant une page réduite à 500 points : « lisse de rechange » est devenu « prise de recharge ». Le schéma contrôle la forme, l'arithmétique les nombres, personne les mots.

**Question à poser** : Où regardez-vous en premier ?

**Durée** : 6 minutes.
:::

## De la page au magasin

![](diagrams/incident.dot){width=100%}

::: notes
**À dire** : Chaque étape a fait son travail. Personne n'a ouvert l'image réduite.

**Durée** : 4 minutes.
:::

## Une étiquette, pas un détecteur

![](diagrams/provenance.dot){width=100%}

::: notes
**À dire** : C2PA. L'étiquette dit qui affirme. La capture d'écran la perd.

**Question à poser** : Un mensonge peut-il être bien signé ?

**Durée** : 5 minutes.
:::

## Voix et images des personnes

- Dire que c'est une machine, dès le début
- Un accord écrit pour copier une voix
- Jamais d'identification par la voix seule
- Jeter le son dès que possible

::: notes
**À dire** : Article 50 du règlement européen, chapitre 24 pour le détail.

**Durée** : 4 minutes.
:::

# Étude de cas

## McDonald's, 2021 à 2024

- Commande vocale dans plus de cent restaurants
- Essai arrêté en juillet 2024
- Accents et dialectes, disent deux sources
- 80 à 85 % de justesse, estime un analyste

::: notes
**À dire** : CNBC, 17 juin 2024. Les chiffres sont ceux d'un analyste, pas de l'entreprise.

**Question à poser** : 85 %, est-ce bon ?

**Durée** : 6 minutes.
:::

## 85 % pour qui ?

- 300 voitures : 45 commandes à corriger par jour
- Mesurer par accent, par âge, par bruit
- Mesurer la commande, pas les mots
- Une sortie vers une personne

::: notes
**À dire** : Une moyenne cache les personnes mal servies.

**Durée** : 4 minutes.
:::

# Conclusion

## À retenir

- Regardez l'image envoyée, écoutez le son envoyé
- Un modèle qui devine répond toujours
- L'arithmétique juge mieux qu'une consigne
- Phrase par phrase, et interruptible
- La mémoire de ce qui a été **entendu**

::: notes
**À dire** : Relire à voix haute, puis demander un exemple de chaque point.

**Durée** : 4 minutes.
:::

## L'atelier

- Trois heures : regarder, écouter, répondre, se taire
- Un programme sans aucun modèle, testé sans micro
- Une prédiction écrite avant chaque mesure

::: notes
**À dire** : Le meneur, en six langages.

**Durée** : 3 minutes.
:::
