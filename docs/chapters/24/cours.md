# Fiche du chapitre

| | |
|----------|------------------------------|
| Niveau | Expert |
| Durée | 6 h encadrées (cours 2 h, pratique 3 h, évaluation 1 h) et 2 h personnelles |
| Prérequis | Chapitre 23 (sécurité des applications agentiques) |
| Chapitres liés | 15 (mémoire), 18 (approbation), 21 (évaluation), 22 (traces), 25 (déploiement) |

# Objectifs

| Niveau | Objectif | Critère de réussite |
|------|------------|------------|
| Connaître | Citer les textes et normes applicables | Associer obligation et texte |
| Expliquer | Expliquer le classement par niveau de risque | Six systèmes classés et justifiés |
| Développer | Rédiger le dossier de risques d'un système | Dossier complet et traçable |
| Diagnostiquer | Repérer une non-conformité | Cinq écarts trouvés dans un dossier fictif |
| Concevoir | Concevoir une gouvernance proportionnée | Rôles, registre et revues définis |

# Le problème

Lina dirige le recrutement d'une entreprise de services. Neuf mille candidatures par an. Un éditeur lui vend un outil : il lit les CV, donne une note sur 100, propose les dix meilleurs. « Rassurez-vous, dit-il, une personne valide **chaque** décision. »

Un an plus tard, une candidate refusée demande pourquoi. Lina ouvre le journal :

```text
candidature,note,proposition,decision,lecture_s
C0001,91,garder,garder,3
C0002,46,refuser,refuser,4
C0003,47,refuser,refuser,3
```

Cent vingt décisions. Trois secondes de lecture chacune. La personne a suivi la machine **cent vingt fois sur cent vingt**.

Le programme n'a aucun bogue. Les serveurs sont sûrs, au sens du chapitre 23. Et pourtant, quelque chose ne va pas du tout. Qui a décidé de refuser cette candidate ? Selon quel critère ? L'outil note-t-il les femmes comme les hommes ? Qui l'a vérifié, et quand ? Personne ne sait répondre. Voilà le vrai problème.

![Un contrôle humain peut n'être qu'un tampon](images/tampon.jpg){#fig:tampon width=52%}

**La question de ce chapitre** : comment pouvoir répondre, à tout moment, à *que fait ce système, à qui peut-il nuire, qui en répond, et où est la preuve ?*

On appelle cela la **gouvernance**. Le mot intimide. Il veut dire : savoir qui décide, sur quoi, et comment on vérifie.

::: attention
**Ceci n'est pas un avis juridique.** Ce chapitre vous apprend à lire les textes, à préparer un dossier et à poser les bonnes questions à un juriste. Il ne le remplace pas. Les textes ont été relus le 25 décembre 2026. Ils **ont changé en juillet 2026** : méfiez-vous des articles plus anciens, ils donnent souvent de mauvaises dates.
:::

# Concepts

## Trois familles de textes, que l'on confond toujours

« Sommes-nous conformes ? » Conformes à quoi ? Commençons par trier.

![Trois familles. Seule la première oblige](diagrams/textes.dot){#fig:textes width=96%}

- **La loi.** Elle oblige. Une autorité contrôle, et sanctionne. Ici : le règlement européen sur l'IA [@ue2024aiact] et le RGPD [@ue2016rgpd].
- **La norme.** Elle décrit une bonne organisation. On la suit parce qu'on le veut, ou parce qu'un client l'exige. Un organisme indépendant peut **certifier** que vous la suivez. Ici : ISO/IEC 42001 et ISO/IEC 27001.
- **Le guide.** Il aide à réfléchir. Personne ne vous certifie. Ici : le cadre du NIST [@nist2023airmf].

Un certificat ISO ne prouve pas que vous respectez la loi. Un système légal peut être dangereux. Les trois se complètent, aucune ne remplace les autres.

## Le règlement sur l'IA : il classe des usages

On l'appelle souvent *AI Act*. Son idée tient en une phrase : **plus un usage peut nuire à des personnes, plus il a d'obligations**.

Remarquez le mot : *usage*. Le règlement ne demande pas si votre modèle est gros, récent ou ouvert. Le même modèle peut ranger des courriels ou trier des candidats. Ce ne sont pas les mêmes obligations, car ce ne sont pas les mêmes dégâts.

![On pose les questions dans cet ordre, et la première réponse gagne](diagrams/classer.dot){#fig:classer width=100%}

| Classe | Exemple | Ce que l'on doit faire |
|-----|---------|-----------|
| **Interdit**, article 5 | déduire les émotions des salariés ; noter les citoyens ; aspirer des visages sur Internet | arrêter |
| **Haut risque**, article 6 | trier des candidatures ; noter la solvabilité d'un particulier ; corriger un examen | un dossier complet, voir plus loin |
| **Transparence**, article 50 | un assistant qui parle à des clients ; une image produite par IA | le dire |
| **Minimal** | un filtre de courriels indésirables | rien de propre à ce texte |

Essayons (`01_classer.py`) :

```text
détecter l'humeur des salariés              INTERDIT      émotions au travail, article 5(1)(f)
trier des candidatures                      HAUT RISQUE   emploi, point 4
noter la solvabilité d'un particulier       HAUT RISQUE   services essentiels, point 5(b)
ranger des candidatures par date d'arrivée  exception     emploi, point 4 : écrire l'évaluation, enregistrer
répondre aux clients d'une boutique         transparence  article 50
filtrer les courriels indésirables          minimal       aucune obligation propre, le RGPD reste
```

Trois lignes méritent que l'on s'arrête.

**La première.** Vous avez le consentement des salariés ? Peu importe. L'interdiction ne prévoit que deux exceptions : une raison médicale, ou de sécurité.

**La quatrième.** Elle touche au recrutement, et pourtant elle échappe au haut risque. L'article 6(3) prévoit une exception pour les tâches étroites, qui n'influencent pas vraiment la décision. Attention, elle a un piège : **si le système évalue des personnes, l'exception tombe**. Le texte parle de *profilage* : utiliser des données sur quelqu'un pour prédire ce qu'il vaut ou ce qu'il fera. Et l'exception ne dispense pas d'écrire. Le fournisseur note pourquoi il s'estime exempté, et inscrit le système dans une base européenne.

**La dernière.** « Minimal » veut dire : ce texte-ci ne demande rien. Un courriel contient des données personnelles. Le RGPD, lui, demande toujours quelque chose.

::: question
Votre assistant interne lit les journaux des serveurs. Il est classé « transparence ». Un chef d'équipe demande : « Peut-il me dire qui a travaillé tard ce mois-ci ? » Même programme, mêmes données. Que se passe-t-il ?
:::

::: reponse
L'usage a changé, donc la classe aussi. Surveiller ou évaluer le comportement de salariés figure à l'annexe III, point 4 : haut risque. Personne n'a modifié une ligne de code. C'est pourquoi notre registre a une case **« usages exclus »**, écrite *avant* que l'on demande.
:::

### Quel rôle jouez-vous ?

- Le **fournisseur** développe un système, ou le fait développer, et le met en service **sous son nom**.
- Le **déployeur** utilise le système, sous sa responsabilité, dans son travail.

Lina est déployeuse. L'éditeur est fournisseur. Et vous, avec votre assistant bâti sur un modèle ouvert ? Vous l'avez assemblé et mis en service sous votre nom : vous êtes **les deux**.

Un déployeur peut devenir fournisseur sans l'avoir voulu. L'article 25 cite trois chemins : mettre son nom sur un système à haut risque ; le modifier de façon substantielle ; ou changer son **but**, si bien qu'il devient à haut risque. Le chef d'équipe de tout à l'heure vient d'emprunter le troisième.

### Le calendrier, et sa grande correction

Le règlement s'applique par étapes. En juillet 2026, un nouveau règlement a repoussé la plus grosse [@ue2026omnibus]. Demandons ce qui vaut aujourd'hui (`02_calendrier.py`) :

```text
2025-02-02  EN VIGUEUR  pratiques interdites, article 5 (tous)
2025-02-02  EN VIGUEUR  aider le personnel à comprendre l'IA, article 4 (tous)
2025-08-02  EN VIGUEUR  modèles à usage général, chapitre V (fournisseurs de modèles)
2026-08-02  EN VIGUEUR  transparence, article 50 (fournisseurs et déployeurs)
2026-12-02  EN VIGUEUR  interdiction des images intimes sans accord, article 5(1)(ba) (tous)
2026-12-02  EN VIGUEUR  marquage du contenu produit, systèmes déjà vendus avant août 2026 (fournisseurs)
2027-12-02  dans 342 j  haut risque, annexe III (fournisseurs et déployeurs)
2028-08-02  dans 586 j  haut risque dans un produit réglementé, annexe I (fournisseurs et déployeurs)
```

« Haut risque : décembre 2027. Nous avons le temps. » Lina doit-elle attendre ? Non, pour deux raisons. Constituer des preuves prend des mois : on ne reconstruit pas un journal qui n'a jamais existé. Et surtout, **le RGPD s'applique déjà**, depuis 2018. L'étude de cas de ce chapitre a coûté 825 millions d'euros sans une ligne du règlement sur l'IA.

## Le RGPD : il protège des personnes

Le RGPD ne s'intéresse pas à l'IA. Il demande : utilisez-vous des données qui concernent une **personne** identifiable ? Un nom, bien sûr. Un numéro de client aussi. Une adresse IP. Une question tapée dans un assistant.

Si oui, six questions, toujours les mêmes :

| Question | Le mot juridique | Article |
|--------|-------|---|
| Pour quoi faire, exactement ? | finalité | 5 |
| Qu'est-ce qui m'y autorise ? | base légale : contrat, obligation, consentement, intérêt légitime… | 6 |
| Ai-je besoin de **tout** cela ? | minimisation | 5 |
| Combien de temps ? | limitation de la conservation | 5 |
| La personne le sait-elle ? | information | 13 et 14 |
| Peut-elle voir, corriger, effacer, refuser ? | droits | 15 à 22 |

Deux règles pèsent particulièrement sur vous.

**L'article 22.** Une décision **entièrement automatisée** qui touche sérieusement une personne est interdite par principe. Refuser un crédit, fermer un compte, écarter une candidature. Trois exceptions existent : un contrat qui l'exige, une loi, un consentement explicite. Même alors, la personne doit pouvoir obtenir l'intervention d'un humain, donner son avis et contester.

**L'article 33.** Une fuite de données personnelles se signale à l'autorité **dans les 72 heures**, sauf si elle ne présente probablement aucun risque pour les personnes. L'incident du chapitre 23 entre-t-il dans ce cas ? Relisez-le avec cette question.

::: attention
Une réforme du RGPD est en discussion à Bruxelles. En décembre 2026, elle n'est **pas adoptée**. Ne construisez rien sur un projet de texte.
:::

## Qu'est-ce qu'un risque ?

Un risque est un dégât possible, pour **quelqu'un**, par un **chemin**. « L'IA peut se tromper » n'est pas un risque. « Une candidate compétente est écartée parce que son parcours est inhabituel » en est un. On peut la chercher, la compter, la défendre.

Pour ordonner les risques, on multiplie souvent la gravité par la probabilité. C'est simple, et parfois dangereux (`03_ordre_des_risques.py`) :

```text
gravité × probabilité              gravité d'abord
 6  mauvaise date de livraison     4·1  refus injuste d'un crédit
 4  réponse mal mise en page       4·1  fuite de dossiers médicaux
 4  refus injuste d'un crédit      2·3  mauvaise date de livraison
 4  panne d'une heure              2·2  panne d'une heure
 4  fuite de dossiers médicaux     1·4  réponse mal mise en page
```

À gauche, une réponse mal mise en page vaut autant qu'une fuite de dossiers médicaux. La multiplication a effacé la différence. À droite, nous classons d'abord par **gravité** : ce qui ne se répare pas passe devant, même si c'est rare.

La **gravité** se juge du côté de la personne touchée, jamais du vôtre. « Cela ne nous coûterait rien » n'est pas une gravité faible.

### Équitable, pour qui ?

« Notre modèle se trompe dans 8 % des cas. » Bonne nouvelle ? Regardez de plus près. Mille demandes de crédit inventées (`04_equite_par_groupe.py`) :

```text
groupe            personnes  erreurs  refus injustes
tout le monde          1000     8.0%            8.0%
moins de 60 ans         900     5.6%            5.0%
60 ans et plus          100    30.0%           37.5%
```

Plus d'une personne solvable sur trois est refusée à tort après 60 ans. La moyenne le cachait, car ce groupe est petit. **Une moyenne ne nuit à personne. Une erreur, si.** Mesurez toujours par groupe.

Encore faut-il connaître l'âge, le sexe ou l'origine pour mesurer. Or ce sont parfois des données sensibles. L'article 4a, ajouté en 2026, permet de les utiliser pour détecter et corriger un biais, sous six conditions strictes. Faites valider ce point par un juriste.

## Un contrôle humain, ou un tampon ?

Presque tous les dossiers contiennent la phrase « une personne valide ». Elle se vérifie, dans le journal (`06_humain_ou_tampon.py`) :

```text
équipe A : 412 décisions, 3 s en médiane, machine suivie 100% → tampon
équipe B : 200 décisions, 35 s en médiane, machine suivie 90% → contrôle plausible
```

Que faut-il pour qu'un contrôle soit réel ? L'article 26 demande des personnes qui ont **la compétence, la formation, l'autorité et le soutien** nécessaires. Traduisons :

- elle a le **temps** : si l'objectif est de 400 dossiers par jour, elle ne contrôle rien ;
- elle voit les **raisons**, pas seulement une note ;
- elle peut dire **non** sans devoir se justifier davantage que pour un oui ;
- on **mesure** ses désaccords. Zéro désaccord n'est pas un succès. C'est une alarme.

Une astuce pratique : glissez de temps en temps un cas dont vous connaissez la réponse, et où la machine se trompe. La personne le voit-elle ?

# Architecture

## Un cadre pour penser : quatre verbes

Par où commencer ? Le NIST, l'institut américain des normes, propose quatre fonctions [@nist2023airmf]. Elles tournent en boucle.

![Gouverner entoure tout le reste](diagrams/nist.dot){#fig:nist width=84%}

| Fonction | La question | Chez Lina |
|----|------|-----------|
| **Govern**, gouverner | qui décide, selon quelles règles ? | personne n'est responsable de l'outil de tri |
| **Map**, situer | à quoi sert-il, qui touche-t-il ? | 9 000 personnes par an, qui n'ont pas choisi |
| **Measure**, mesurer | comment sait-on qu'il va bien ? | aucune mesure par groupe |
| **Manage**, traiter | que fait-on de ce qu'on a trouvé ? | rien, puisqu'on n'a rien trouvé |

Dans les entreprises, on commence presque toujours par *Measure* : un tableau de bord, des courbes. Sans *Map*, on mesure ce qui est facile, pas ce qui nuit.

**Où en est ce cadre ?** La version définitive reste la 1.0, de janvier 2023. Le 9 décembre 2026, le NIST a publié un **projet** de version 2.0, ouvert aux commentaires jusqu'au 8 février 2027. Il garde les quatre fonctions et leurs 72 sous-catégories, et remplace l'expression « artificial intelligence » par « super intelligence », à la suite d'un décret présidentiel [@nist2026draft]. Citez la 1.0, et suivez le projet.

## Deux normes : une pour l'IA, une pour l'information

Une norme de **système de management** ne dit pas si votre modèle est bon. Elle dit : votre organisation a-t-elle une façon stable de fixer des règles, de les suivre, de vérifier et de corriger ?

| | ISO/IEC 42001:2023 | ISO/IEC 27001:2022 |
|----|---------|---------|
| Sujet | la gestion de l'IA | la sécurité de l'information |
| Question | nos usages de l'IA sont-ils maîtrisés ? | nos informations sont-elles protégées ? |
| Un document typique | évaluation de l'impact d'un système | liste des mesures de sécurité retenues, et pourquoi |
| Certifiable | oui, volontairement | oui, volontairement |

Elles ont la même charpente : comprendre le contexte, engager la direction, planifier, soutenir, agir, évaluer, améliorer. Une organisation déjà certifiée 27001 ne repart donc pas de zéro. Le texte de ces normes est payant : ce cours en décrit l'esprit, d'après les fiches publiques de l'ISO [@iso2023aims].

::: question
Un fournisseur vous montre son certificat ISO/IEC 42001. Quelles deux questions posez-vous ?
:::

::: reponse
**« Sur quel périmètre ? »** Un certificat peut couvrir un seul service, et pas celui que vous achetez. **« Puis-je voir l'évaluation de ce système-ci ? »** Le certificat parle de l'organisation. Il ne dit rien des erreurs du produit sur *vos* données.
:::

## Quatre documents, pas quarante

La conformité a mauvaise réputation, parce qu'elle produit souvent des classeurs que personne n'ouvre. Notre règle : **un document existe s'il aide à prendre une décision**. Il en reste quatre.

| Document | La décision qu'il permet | Longueur |
|-----|-----------|---|
| **Registre** | quels systèmes avons-nous, et de quelle classe ? | une entrée par système |
| **Risques** | que faut-il réduire d'abord ? | 2 à 10 lignes par système |
| **Analyse d'impact** | a-t-on le droit, et est-ce raisonnable pour les personnes ? | 1 à 5 pages |
| **Fiche de modèle** | puis-je l'utiliser pour **ceci** ? | 1 page |

### Le registre

Voici une entrée du nôtre :

```{include="examples/24/solution/dossier/registre.json" lignes="45-52"}
```

Lisez la justification. Elle ne dit pas « nous ne sommes pas à haut risque ». Elle dit **à quelle condition cela changerait**. Un collègue peut la contester. C'est à cela que l'on reconnaît une bonne justification.

Le RGPD demande aussi un registre, celui des traitements de données (article 30). Tenez-en **un seul**, avec les deux séries de colonnes. Deux registres divergent toujours.

### L'analyse d'impact

Deux textes en demandent une, et on les confond.

| | Analyse de protection des données (AIPD) | Analyse d'impact sur les droits fondamentaux |
|----|---------|---------|
| Texte | RGPD, article 35 | règlement sur l'IA, article 27 |
| Quand | un traitement risque de nuire fortement aux personnes | certains déployeurs de systèmes à haut risque : organismes publics, services publics, crédit, assurance santé et vie |
| Elle regarde | les données | tous les droits : égalité, recours, dignité… |
| Depuis | 2018 | s'appliquera avec le haut risque |

Bonne nouvelle : l'article 27(4) permet de s'appuyer sur la première pour écrire la seconde. La CNIL fournit une méthode, des modèles et un logiciel libre, PIA [@cnil2026aipd].

### La fiche de modèle

En 2019, une équipe de chercheurs propose d'accompagner chaque modèle d'une page, un peu comme la notice d'un médicament [@mitchell2019modelcards]. À quoi sert-il ? À quoi ne **doit-il pas** servir ? Que mesure-t-on, sur qui ? Quelles sont ses limites ?

::: {.minilab titre="Rédiger une fiche de modèle (30 min)"}
Dossier `examples/24/mini-labs/2-fiche`. Écrivez la fiche du modèle de vos ateliers, avec les mesures **que vous avez faites** depuis le chapitre 04. Puis `verifier.py`.
:::

::: reponse
Le vérificateur refuse un nombre sans source, moins de trois limites, et des mots comme « performant » ou « garanti ». La partie la plus utile est « usages exclus ». Notre corrigé écrit par exemple : « Il annonce parfois une action qui n'a pas eu lieu. » C'est désagréable à écrire. C'est exactement ce que le lecteur a besoin de savoir.
:::

## Où sont les données d'une personne ?

« Bonjour, je suis Léa. Effacez tout ce que vous avez sur moi. » Vous avez **un mois** pour répondre (article 12). Vous supprimez sa ligne dans la base des clients. Est-ce fini ? Suivons les copies (`05_ou_est_la_donnee.py`) :

```text
base clients           supprimer la ligne
index de recherche     supprimer les fragments et leurs vecteurs
sauvegarde             laisser expirer, 30 jours, et rejouer l'effacement après toute restauration
journal                durée courte ; numéro au lieu du nom
fournisseur du modèle  le lui demander, garder sa réponse
cache des réponses     vider les entrées
traces                 durée courte ; aucun contenu
jeu d'évaluation       retirer l'exemple
modèle ajusté          difficile : filtrer, puis réentraîner sans l'exemple
```

Neuf endroits. Une application d'IA **copie** beaucoup : elle découpe, elle indexe, elle met en cache, elle trace, elle évalue.

![Une demande d'effacement, du message à la preuve](diagrams/effacer.puml){#fig:effacer width=88%}

Et le **modèle** ? S'il a appris des données de Léa, peut-il les réciter ? Parfois, oui. La CNIL considère que les droits s'exercent aussi sur le modèle, quand il ne peut pas être tenu pour anonyme [@cnil2025droits; @edpb2024opinion]. Mais elle admet que les solutions doivent rester réalistes. Répondre honnêtement est obligatoire ; réentraîner chaque nuit ne l'est pas. Conclusion pratique : **n'ajustez jamais un modèle sur des données personnelles brutes**. Ce que l'on n'a pas appris n'a pas à être oublié.

::: {.minilab titre="Traiter une demande d'effacement (30 min)"}
Dossier `examples/24/mini-labs/3-effacement`. Complétez `effacer`, puis `rejouer`. Cinq tests.
:::

::: reponse
Trois difficultés, dans l'ordre où on les découvre.

1. **Tout ne s'efface pas.** La facture reste : une loi impose de la garder. L'article 17(3) le prévoit. Dites-le à Léa.
2. **Prouver sans garder.** Écrire « Léa a été effacée » garde Léa. On enregistre une **empreinte à clé** de son numéro. Une empreinte ordinaire ne suffit pas : en essayant tous les numéros de client, on retrouve le bon en une seconde.
3. **La sauvegarde la ramène.** Une panne, on restaure hier : Léa est revenue. D'où `rejouer`, à lancer après **toute** restauration.
:::

# Workflow complet

Un dossier vrai lundi peut être faux jeudi. Quelqu'un a changé une phrase de la consigne. Personne n'a pensé au dossier. Comment le savoir ?

![La porte : le dossier décrit-il encore ce que l'on livre ?](diagrams/porte.dot){#fig:porte width=100%}

| Nœud | Il reçoit | Il fait | Si cela tourne mal |
|----|------|---------|---------|
| 1. Changement | un commit, ou l'horloge du lundi | lance la porte | sans horloge, une revue expire en silence |
| 2. Forme | registre et risques | cherche les cases vides, les dates passées | liste d'écarts, porte fermée |
| 3. Preuves | les tests nommés dans les risques | **les joue** | un test rouge, ou injouable : fermée |
| 4. Signatures | les fichiers surveillés | compare leur empreinte à celle qui a été signée | « a changé depuis la relecture de… » |
| 5. Personne | la liste de ce qui a bougé | relit les risques du système, puis signe | elle refuse : le changement attend |
| 6. Livraison | une porte ouverte | continue, comme au chapitre 03 | |

Le nœud 4 est le plus original. Chaque système du registre nomme les fichiers qui **font son comportement** : la consigne, les outils, la politique. La signature porte sur eux, et sur les lignes du dossier :

```{include="examples/24/workflows/conformite/porte.py" lignes="22-33"}
```

Essayons. Dans la consigne de notre agent, « Tu aides le service d'exploitation » devient « Tu aides **vite** le service d'exploitation ». Un seul mot.

```text
preuve jouée  test_agent.py
preuve jouée  test_sorties.py
…
FERMÉE  Assistant d'exploitation : a changé depuis la relecture de Responsable qualité, le 2026-12-25
La porte reste fermée.
```

Regardez bien : **tous les tests passent**. Aucun programme ne peut dire si « vite » est grave. Il peut dire que quelqu'un doit regarder. Au chapitre 23, une consigne modifiée avec de bonnes intentions avait rendu l'agent moins obéissant à sa vraie utilisatrice.

::: attention
**Une signature ne prouve pas une lecture.** Si l'on ferme la porte dix fois par jour, on signera sans lire, comme l'équipe A. Surveillez peu de fichiers : ceux qui changent ce que vivent les personnes.
:::

## Le dossier de la plateforme, et ce qu'il a trouvé

Nous avons écrit le dossier du fil rouge. Quatre systèmes, huit risques. Une case du registre nous a arrêtés : *durée de conservation des questions*. Nous avons cherché dans le code. La réponse était : **pour toujours**. La table existe depuis le chapitre 02, et rien ne l'a jamais vidée.

Vingt chapitres de tests n'avaient rien vu, et c'est normal : rien n'était cassé. Il fallait **poser la question**. L'incrément 24 ajoute l'oubli automatique :

```{include="fil-rouge/api/assistant/conservation.py" lignes="8-13"}
```

Un réglage oublié donne trente jours. Un zéro, que l'on pourrait prendre pour « illimité », empêche le démarrage. Le doute penche du côté des personnes.

C'est notre meilleur argument pour ce travail. Un bon dossier **trouve des défauts**. S'il n'en trouve aucun, il décrit sans doute un système imaginaire.

# Technologies

<!-- acteurs donnees-personnelles : Données personnelles -->

Presidio repère des données personnelles dans un texte et les masque : noms, téléphones, cartes bancaires. Sa documentation prévient elle-même qu'il ne trouvera pas tout. Utilisez-le **avant** un journal ou un jeu d'évaluation, en plus d'une durée courte. Jamais comme excuse pour tout garder. Nous ne l'avons pas exécuté dans ce chapitre.

| Besoin | Commencez par | Passez à un outil spécialisé quand |
|-------|------|--------|
| Registre | un fichier JSON ou un tableau partagé, dans le dépôt | plus de trente systèmes, plusieurs services |
| Risques | la même chose, avec des preuves qui se jouent | un auditeur extérieur demande un format précis |
| Analyse d'impact | le logiciel PIA de la CNIL, libre | |
| Masquage | ne pas collecter ; puis des règles simples | des textes libres en volume : Presidio |
| Suivi des modèles | la fiche, à côté du modèle | dix modèles en service : un registre de modèles, chapitre 26 |

Des plateformes commerciales de « gouvernance de l'IA » promettent la conformité. Elles rangent bien les documents. Aucune ne peut savoir si votre phrase « une personne valide » est vraie.

# Référence technique

## Quel texte pour quelle obligation ?

| Obligation | Texte | Qui |
|---------|------|------|
| Ne pas utiliser une pratique interdite | IA, article 5 | tous |
| Aider le personnel à comprendre l'IA | IA, article 4 | fournisseurs, déployeurs |
| Dire que l'on parle à une machine | IA, article 50(1) | fournisseur |
| Marquer un contenu produit, de façon lisible par une machine | IA, article 50(2) | fournisseur |
| Signaler un hypertrucage, ou un texte d'intérêt public produit par IA | IA, article 50(4) | déployeur |
| Tenir un registre des traitements | RGPD, article 30 | responsable du traitement |
| Encadrer un prestataire par contrat | RGPD, article 28 | responsable du traitement |
| Répondre à une personne en un mois | RGPD, article 12 | responsable du traitement |
| Signaler une violation en 72 heures | RGPD, article 33 | responsable du traitement |
| Analyse d'impact des données | RGPD, article 35 | responsable du traitement |
| Intervention humaine sur une décision automatisée | RGPD, article 22 | responsable du traitement |

Un délai peut être prolongé dans certains cas : le mois de l'article 12 peut l'être de deux mois, si la demande est complexe et si la personne est prévenue.

## Haut risque : le dossier du fournisseur

| Article | Demande | Où vous l'avez déjà fait |
|--|---------|--------|
| 9 | gestion des risques, pendant toute la vie du système | ce chapitre |
| 10 | données d'entraînement et de test adaptées, biais cherchés | chapitres 07 et 21 |
| 11 | documentation technique | fiche de modèle, dossier |
| 12 | journaux automatiques | chapitres 22 et 23 |
| 13 | notice claire pour le déployeur | fiche de modèle |
| 14 | contrôle humain possible **par conception** | chapitre 18 |
| 15 | exactitude, robustesse, cybersécurité | chapitres 21 et 23 |
| 17 | système de gestion de la qualité | ISO/IEC 42001 aide, sans suffire |
| 72, 73 | surveillance après la vente, incidents graves signalés | chapitre 29 |

Un incident grave se signale au plus tard 15 jours après en avoir eu connaissance ; 10 jours après un décès ; 2 jours pour l'atteinte grave d'une infrastructure critique.

## Haut risque : le travail du déployeur

L'article 26 en dresse la liste. L'essentiel :

1. suivre la notice du fournisseur ;
2. confier le contrôle à des personnes compétentes, formées, avec de l'autorité ;
3. fournir des données pertinentes, si l'on choisit ce qui entre ;
4. surveiller, et prévenir le fournisseur en cas de risque ;
5. garder les journaux au moins **six mois** ;
6. informer les salariés et leurs représentants, au travail ;
7. informer les personnes sur lesquelles une décision est prise.

## Les amendes maximales

| Faute | Montant | Ou part du chiffre d'affaires mondial |
|--------|--|--|
| Pratique interdite | 35 millions € | 7 % |
| Haut risque ou transparence | 15 millions € | 3 % |
| Information fausse donnée à une autorité | 7,5 millions € | 1 % |
| RGPD, les fautes les plus graves | 20 millions € | 4 % |

Le plus **élevé** des deux s'applique. Pour une petite ou moyenne entreprise, le règlement sur l'IA retient le plus **bas**. Le montant réel dépend de la gravité, de la durée, et de ce que vous avez fait pour réparer.

## Le contrôleur de dossier

| Écart signalé | Pourquoi |
|---------|-----------|
| justification absente ou d'un mot | on ne peut pas contester « n/a » |
| responsable « l'équipe », « tout le monde » | personne ne répondra |
| exception 6(3) sans dire « aucun profilage » | c'est la condition que l'on oublie |
| données personnelles sans durée | la réponse est souvent « pour toujours » |
| preuve introuvable, ou hors du dépôt | une intention n'est pas une preuve |
| gravité 4 non réduite, sans échéance | on la reportera |
| système sans aucun risque | c'est rarement vrai |

```bash
python3 examples/24/outil/controler.py DOSSIER --date 2027-01-15     # 0 : rien, 1 : des écarts, 2 : illisible
```

Il vérifie la **forme**. Un dossier entièrement faux, bien rempli, passe sans un mot. L'incident de ce chapitre vous le montrera.

# Sécurité

Le dossier contient la liste de vos faiblesses. C'est un document **sensible**.

- Rangez-le avec le code, avec les mêmes droits d'accès. Pas dans un dossier partagé avec tout le monde.
- Aucune donnée réelle dans un exemple, une capture d'écran ou une preuve.
- La porte **exécute** les tests nommés dans `risques.json`. Qui peut écrire dans ce fichier peut donc lancer du code. Elle refuse tout chemin hors du dépôt, et ne doit tourner que sur du code relu.
- La liste des personnes effacées est elle-même une donnée : empreinte à clé, clé rangée ailleurs.

Un journal utile à la sécurité peut gêner la vie privée. Le chapitre 23 veut tout écrire ; celui-ci veut effacer vite. On les réconcilie en écrivant **qui, quoi, quand, quelle règle**, jamais le contenu, puis en fixant une durée.

# Coûts et performance

- **La porte** : moins d'une minute, sept tests compris. Négligeable.
- **Écrire** le dossier d'une petite plateforme : comptez l'heure de l'atelier pour un premier jet, puis une demi-heure par trimestre. Un système à haut risque demande des semaines, et des spécialistes.
- **Le contrôle humain** coûte cher. Relire 9 000 candidatures à 2 minutes l'une, c'est 300 heures par an. Si ce temps n'est pas au budget, le contrôle n'aura pas lieu. Faites ce calcul **avant** d'écrire la phrase.
- **Oublier** fait gagner : une base plus petite, une fuite moins grave, une demande d'effacement plus simple.

**Proportionné** est le mot important. Un filtre de courriels et un tri de candidatures ne méritent pas la même épaisseur. Mettez votre temps là où une personne peut être blessée.

# Étude de cas

::: {.cas titre="Uber, 2026 : 825 millions d'euros pour des comptes fermés par une machine"}
Des chauffeurs perdent l'accès à leur compte. Le système a **soupçonné** une fraude, ou leurs notes de clients étaient trop basses. Suspendus pour un temps, parfois exclus pour de bon. Sans compte, pas de course, donc pas de revenu. En France, 171 chauffeurs se plaignent, par la Ligue des droits de l'Homme. L'affaire concerne des faits de 2018 à 2022. L'autorité néerlandaise, compétente parce que le siège européen y est installé, a travaillé avec la CNIL. En août 2026, elle annonce une amende de **824 990 000 euros** [@edpb2026uber; @cnil2026uber].
:::

![Du soupçon à la perte de revenu, sans rencontrer personne](diagrams/uber.dot){#fig:uber width=100%}

Deux fautes sont retenues :

1. **L'article 22** : des décisions entièrement automatisées, aux conséquences sérieuses.
2. **L'article 13** : les chauffeurs n'avaient pas été assez informés de l'existence de ces décisions.

L'entreprise a mis fin aux pratiques en cause. Elle a **fait appel**, et aucune décision de justice définitive n'est tombée. Nous décrivons donc la position de l'autorité, pas une vérité judiciaire. Une sanction peut tomber : en mars 2026, le tribunal de Rome a annulé l'amende de 15 millions infligée à OpenAI par l'autorité italienne, le nœud du litige étant de savoir quelle autorité nationale était compétente [@garante2026openai; @diritto2026openai].

Que devez-vous en retenir ?

- **Le texte a 2018 pour date d'application, pas 2027.** Aucune IA générative dans cette histoire. Une règle automatique suffit.
- **Un soupçon n'est pas une preuve.** « Suspect » aurait dû ouvrir un dossier, lu par quelqu'un. Il a fermé un compte.
- **Regardez la conséquence, pas la technique.** Le même signal, envoyé à une personne qui enquête, aurait été un outil banal.
- **Et Lina ?** Son recruteur existe. Mais à trois secondes par dossier, une autorité pourrait bien demander s'il change quoi que ce soit.

::: question
Vous gardez ce système de détection de fraude. Que modifiez-vous, dans l'ordre ?
:::

::: reponse
1. Le signal **n'agit plus** : il crée un dossier, avec ses raisons.
2. Une personne formée décide, dans un délai court.
3. Le chauffeur est prévenu **avant**, avec le motif, et peut répondre.
4. En cas d'urgence réelle, une mesure limitée et courte, avec une revue le jour même.
5. On mesure : combien de soupçons étaient faux ? Pour quels groupes ?
:::

# Erreurs classiques

| Erreur | Ce que l'on voit | Correction |
|-------|--------|--------|
| « Nous utilisons le modèle X, il est conforme » | la question de l'usage n'est pas posée | classer l'usage, pas le modèle |
| « Un humain valide, donc pas de haut risque » | annexe III oubliée | l'humain est une **obligation** du haut risque, pas une sortie |
| « Le haut risque, c'est pour 2027 » | rien n'est mesuré | le RGPD s'applique aujourd'hui |
| Recopier un modèle de dossier | les risques d'une autre entreprise | partir des personnes touchées |
| « Responsable : l'équipe » | l'échéance passe | un nom ou une fonction |
| Une preuve qui est une phrase | « contrôlé régulièrement » | un test, une mesure, une date |
| Moyenne excellente | un groupe est maltraité | mesurer par groupe |
| Tout garder « au cas où » | une fuite de dix ans | une durée par donnée, appliquée par un programme |
| Effacer dans la base seulement | la personne revient par le cache | suivre les copies |

## L'incident : un dossier de conformité contient cinq écarts

::: {.incident titre="« Tout est en ordre »"}
La société Lumen Emploi, **fictive**, vous envoie son dossier avant un audit. Quatre fichiers, dans `examples/24/incident`. Trente minutes. Lisez **avant** de lancer l'outil, et notez ce qui vous gêne.
:::

L'outil trouve trois écarts :

```text
ÉCART  Assistant des salariés : revue dépassée depuis le 2026-09-30
ÉCART  R2 : preuve introuvable : mesures/ecarts-2026-T3.csv
ÉCART  R3 : personne n'a accepté ce qui reste
```

Ils se corrigent en une heure. Il en manque deux. Ce sont les graves, et aucun programme ne les a vus.

- **Le classement.** « Transparence », dit le registre. Or la finalité dit : *donner une note sur 100 à chacun et proposer les dix meilleurs*. C'est noter et classer des candidats : annexe III, point 4. Et la case `profilage: false` est fausse. La justification contient la phrase magique : « un recruteur valide ».
- **Le contrôle humain.** 120 décisions, 3 secondes en médiane, aucun désaccord. L'analyse affirme que le recruteur « dispose de l'autorité pour s'en écarter ». Peut-être. Il ne l'a jamais fait.

Observez comment les écarts se tiennent. R2 affirme que les écarts entre groupes sont mesurés. Le fichier n'existe pas. **La seule mesure qui aurait pu révéler le problème est celle qui manque.** Dans un audit, une preuve absente est rarement un hasard.

Que fait-on aujourd'hui ? On suspend les **refus** proposés par l'outil : un recruteur relit, sans la note. On garde les journaux. On prévient la direction et la personne chargée de la protection des données. Ensuite seulement, on corrige le dossier.

# Synthèse

::: retenir
- On classe un **usage**, jamais un modèle. L'usage change, la classe change.
- La loi oblige, la norme organise, le guide aide. Aucun ne remplace l'autre.
- Le haut risque attend décembre 2027. Le **RGPD n'attend pas**.
- Un risque : un dégât, pour quelqu'un, par un chemin. La gravité passe avant la probabilité.
- Une moyenne cache un groupe.
- « Une personne valide » se **mesure** : du temps, des raisons, des désaccords.
- Une preuve se joue. Une phrase n'est qu'une intention.
- Une donnée a une durée, et un programme l'applique.
- Un dossier qui ne trouve aucun défaut décrit un système imaginaire.
:::

L'atelier vous attend : le dossier de **votre** plateforme. Au chapitre 25, elle partira en production, et la porte partira avec elle.

# Glossaire

<!-- glossaire -->

# Références en ligne

- Règlement européen sur l'IA, texte d'origine : <https://eur-lex.europa.eu/eli/reg/2024/1689/oj>
- Règlement de juillet 2026 qui le modifie : <https://eur-lex.europa.eu/eli/reg/2026/1744/oj>
- Texte modifié, article par article, avec les changements marqués (site non officiel, en anglais) : <https://artificialintelligenceact.eu/ai-act-explorer/>
- RGPD : <https://eur-lex.europa.eu/eli/reg/2016/679/oj>
- CNIL, analyse d'impact et logiciel PIA : <https://www.cnil.fr/fr/RGPD-analyse-impact-protection-des-donnees-aipd>
- CNIL, droits des personnes et IA : <https://www.cnil.fr/fr/ia-respecter-lexercice-des-droits-des-personnes>
- CNIL, registre des traitements : <https://www.cnil.fr/fr/RGPD-le-registre-des-activites-de-traitement>
- CNIL, notifier une violation : <https://www.cnil.fr/fr/services-en-ligne/notifier-une-violation-de-donnees-personnelles>
- NIST, cadre de gestion des risques de l'IA, version 1.0 : <https://doi.org/10.6028/NIST.AI.100-1>
- NIST, profil pour l'IA générative : <https://doi.org/10.6028/NIST.AI.600-1>
- ISO/IEC 42001 : <https://www.iso.org/standard/42001>
- ISO/IEC 27001 : <https://www.iso.org/standard/27001>

Les adresses ont été consultées le 25 décembre 2026. Les pages de l'ISO et d'EUR-Lex refusent les lectures automatiques : elles s'ouvrent dans un navigateur.
