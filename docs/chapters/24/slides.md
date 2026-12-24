# Le problème

## « Une personne valide »

```text
note  proposition  décision  lecture
  91  garder       garder    3 s
  46  refuser      refuser   4 s
  47  refuser      refuser   3 s
```

- 9 000 candidatures par an
- 120 décisions, 120 fois d'accord avec la machine

::: notes
**À dire** : Lina dirige le recrutement. Aucun bogue, aucun piratage. Cas inventé.

**Question à poser** : Qui a décidé de refuser ?

**Durée** : 5 minutes.
:::

## Un contrôle, ou un tampon ?

![](images/tampon.jpg){height=70%}

::: notes
**À dire** : Question du chapitre : pouvoir dire à tout moment ce que fait le système, à qui il peut nuire, qui en répond, et où est la preuve. Ce cours n'est pas un avis juridique.

**Durée** : 3 minutes.
:::

# Les textes

## Trois familles

![](diagrams/textes.dot){height=70%}

::: notes
**À dire** : La loi oblige. La norme se choisit. Le guide aide. Un certificat ne prouve pas le respect de la loi.

**Question à poser** : Votre entreprise a-t-elle un certificat ? Sur quel périmètre ?

**Durée** : 6 minutes.
:::

## On classe un usage

![](diagrams/classer.dot){height=72%}

::: notes
**À dire** : Pas un modèle. Le même modèle range des courriels ou trie des candidats. Suivre les questions dans l'ordre.

**Durée** : 7 minutes.
:::

## Six exemples

| Usage | Classe |
|---|---|
| humeur des salariés | **interdit** |
| trier des candidatures | haut risque |
| solvabilité d'un particulier | haut risque |
| ranger des CV par date | exception |
| assistant d'une boutique | transparence |
| filtre de courriels | minimal |

::: notes
**À dire** : 01_classer.py. Cacher la colonne de droite et faire voter.

**Question à poser** : Et si les salariés sont d'accord ?

**Durée** : 7 minutes.
:::

## Le piège de l'exception

- Tâche étroite : on peut échapper au haut risque
- Elle **évalue une personne** ? L'exception tombe
- Un humain décide ? Cela ne change **rien**
- L'exception s'écrit, et s'enregistre

::: notes
**À dire** : Article 6(3). Le contrôle humain est une obligation du haut risque, pas une sortie.

**Durée** : 5 minutes.
:::

## Fournisseur ou déployeur ?

- **Fournisseur** : met en service sous son nom
- **Déployeur** : l'utilise, sous sa responsabilité
- Avec votre assistant maison : les deux
- Changer le **but** peut changer le rôle

::: notes
**À dire** : Article 25. « Dis-moi qui a travaillé tard » : même programme, autre usage, haut risque.

**Question à poser** : Quel est votre rôle dans le fil rouge ?

**Durée** : 5 minutes.
:::

## Le calendrier

| Date | Quoi |
|---|---|
| février 2025 | pratiques interdites |
| août 2026 | transparence |
| **décembre 2027** | haut risque, annexe III |
| août 2028 | haut risque, produits réglementés |

::: notes
**À dire** : Corrigé par le règlement 2026/1744, en juillet 2026. Les anciens articles donnent août 2026 pour le haut risque : c'est périmé.

**Question à poser** : Peut-on attendre ?

**Durée** : 5 minutes.
:::

## Le RGPD n'attend pas

- En vigueur depuis **2018**
- Pour quoi ? De quel droit ? Combien de temps ?
- Une personne : réponse en **un mois**
- Une fuite : **72 heures**
- Article 22 : pas de décision grave **entièrement** automatique

::: notes
**À dire** : Une réforme est discutée, elle n'est pas adoptée en décembre 2026.

**Durée** : 7 minutes.
:::

## Mini-lab 1 : classer six systèmes

- Rôle, classe, texte, raison
- Répondre **avant** de lancer le test
- Deux cas se ressemblent, une seule option les sépare

::: notes
**À dire** : 30 minutes. « depot » et « orientation ».

**Durée** : 2 minutes.
:::

# Le risque

## Un dégât, pour quelqu'un, par un chemin

- « L'IA peut se tromper » : trop vague
- « Une candidate compétente est écartée car son parcours est inhabituel » : on peut le chercher
- La gravité se juge du côté de la **personne**

::: notes
**À dire** : 

**Question à poser** : Transformez « le modèle hallucine » en risque.

**Durée** : 5 minutes.
:::

## La multiplication efface

```text
gravité × probabilité       gravité d'abord
6  mauvaise date            refus injuste d'un crédit
4  réponse mal présentée    fuite de dossiers médicaux
4  refus injuste            mauvaise date
4  panne d'une heure        panne d'une heure
4  dossiers médicaux        réponse mal présentée
```

::: notes
**À dire** : 03_ordre_des_risques.py. 4 × 1 = 1 × 4, et pourtant.

**Durée** : 5 minutes.
:::

## 8 % d'erreurs. Pour qui ?

```text
groupe            erreurs  refus injustes
tout le monde        8.0%            8.0%
moins de 60 ans      5.6%            5.0%
60 ans et plus      30.0%           37.5%
```

- La moyenne cache le petit groupe

::: notes
**À dire** : 04_equite_par_groupe.py, données inventées. Montrer d'abord la première ligne seule.

**Question à poser** : 8 %, est-ce bien ?

**Durée** : 5 minutes.
:::

## Un vrai contrôle humain

- Du **temps**, des **raisons**, le droit de dire non
- On compte les désaccords
- Zéro désaccord : une **alarme**
- Glisser un cas piégé, de temps en temps

::: notes
**À dire** : 06_humain_ou_tampon.py. Équipe A : 3 s, 100 % suivie. Équipe B : 35 s, 90 %.

**Question à poser** : Combien de temps faut-il pour lire un CV ?

**Durée** : 5 minutes.
:::

# Organiser

## Quatre verbes

![](diagrams/nist.dot){height=66%}

::: notes
**À dire** : NIST AI RMF 1.0, janvier 2023, toujours la version définitive. Projet 2.0 du 9 décembre 2026, en commentaires jusqu'au 8 février 2027. On commence trop souvent par mesurer.

**Durée** : 6 minutes.
:::

## Deux normes, une charpente

| | 42001 | 27001 |
|---|---|---|
| Sujet | gérer l'IA | protéger l'information |
| Certifiable | oui | oui |
| Obligatoire | non | non |

- Demander : « Sur quel **périmètre** ? »

::: notes
**À dire** : Un certificat parle de l'organisation, pas des erreurs du produit.

**Durée** : 5 minutes.
:::

## Quatre documents

- **Registre** : qu'avons-nous ?
- **Risques** : que réduire d'abord ?
- **Analyse d'impact** : est-ce raisonnable ?
- **Fiche de modèle** : puis-je l'utiliser pour ceci ?

::: notes
**À dire** : Un document existe s'il aide à décider. AIPD : article 35 du RGPD. Droits fondamentaux : article 27 du règlement sur l'IA.

**Durée** : 6 minutes.
:::

## Une bonne justification

> Serveur de formation, sans infrastructure critique. Chez un opérateur critique, […] à reclasser avant tout autre usage.

- Elle dit ce qui la ferait **changer**
- On peut la contester

::: notes
**À dire** : Registre du fil rouge. Comparer à « n/a » ou « un humain valide ».

**Durée** : 4 minutes.
:::

## Mini-lab 2 : la fiche de modèle

- Une page
- Chaque nombre a une **source**
- Trois limites, au moins
- « Performant » est refusé

::: notes
**À dire** : 30 minutes. Utiliser les mesures des chapitres 21 à 23.

**Durée** : 2 minutes.
:::

# Effacer

## Où est Léa ?

- Base, index, cache, sauvegarde
- Journal, traces, jeu d'évaluation
- Chez le fournisseur du modèle
- **Dans** un modèle ajusté

::: notes
**À dire** : 05_ou_est_la_donnee.py : neuf copies. Ne jamais ajuster un modèle sur des données personnelles brutes.

**Question à poser** : Combien de copies dans votre plateforme ?

**Durée** : 5 minutes.
:::

## Une demande, une preuve

![](diagrams/effacer.puml){height=70%}

::: notes
**À dire** : La facture reste, une loi l'impose. L'empreinte a une clé. La sauvegarde ramène Léa : on rejoue.

**Durée** : 5 minutes.
:::

## Mini-lab 3 : effacer

- Partout, sauf ce que la loi garde
- Prouver **sans** écrire son nom
- Et après une restauration ?

::: notes
**À dire** : 30 minutes, cinq tests.

**Durée** : 2 minutes.
:::

# Garder le dossier vrai

## La porte

![](diagrams/porte.dot){width=100%}

::: notes
**À dire** : Le dossier vrai lundi est faux jeudi. La signature porte sur les fichiers qui font le comportement.

**Question à poser** : Quels fichiers surveiller dans votre projet ?

**Durée** : 7 minutes.
:::

## Un seul mot

```text
preuve jouée  test_agent.py
preuve jouée  test_sorties.py
FERMÉE  Assistant d'exploitation : a changé
        depuis la relecture de Responsable qualité
```

- « Tu aides **vite** le service… »
- Tous les tests passent. Une personne doit relire

::: notes
**À dire** : Démonstration possible en direct. Trop de fichiers surveillés : on signe sans lire.

**Durée** : 5 minutes.
:::

## Ce que notre dossier a trouvé

- Case « durée » : impossible à remplir
- Les questions étaient gardées **pour toujours**
- Vingt chapitres de tests n'avaient rien vu
- Incrément 24 : oubli après 30 jours

::: notes
**À dire** : Rien n'était cassé. Il fallait poser la question.

**Durée** : 4 minutes.
:::

# Étude de cas et incident

## Uber : 824 990 000 €

![](diagrams/uber.dot){width=100%}

::: notes
**À dire** : Autorité néerlandaise, août 2026, avec la CNIL. 171 chauffeurs français, faits de 2018 à 2022. Articles 22 et 13 du RGPD. Uber a fait appel, rien n'est définitif.

**Question à poser** : Aucune IA générative ici : que changez-vous d'abord ?

**Durée** : 8 minutes.
:::

## Un dossier « en ordre »

- Quatre fichiers, cinq écarts
- L'outil en trouve **trois**
- Les deux autres sont les plus graves

::: notes
**À dire** : 30 minutes, examples/24/incident. Lire avant de lancer l'outil.

**Durée** : 2 minutes.
:::

## Ce que l'outil ne voit pas

- « Noter et proposer les dix meilleurs », classé *transparence*
- 120 validations, 3 secondes, **0** désaccord
- La mesure absente est celle qui aurait tout révélé

::: notes
**À dire** : À ne montrer qu'après la recherche. Geste du jour : suspendre les refus proposés.

**Durée** : 6 minutes.
:::

# Conclusion

## À retenir

- On classe un **usage**
- Le RGPD s'applique **aujourd'hui**
- Une moyenne cache un groupe
- Une preuve se **joue**
- Un dossier sans défaut décrit un système imaginaire

::: notes
**À dire** : 

**Durée** : 3 minutes.
:::

## L'atelier

- Le dossier de **votre** plateforme
- Quatre usages, des risques, trois actions
- Aucun programme à écrire

::: notes
**À dire** : Une heure. N'inventez jamais un avis juridique : « à valider par… ».

**Durée** : 2 minutes.
:::
