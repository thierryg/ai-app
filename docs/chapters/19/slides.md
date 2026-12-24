# Le problème

## Une matinée magique, trois mois plus tard

- Une matinée : courriel, modèle, dossier créé
- Trois mois après : 11 doublons, 2 factures perdues
- Une facture de 2 500 € classée à **10 €**
- L'outil n'affiche **aucune erreur**

::: notes
**À dire** : Le chemin heureux est la partie facile. L'outil n'est pas mauvais, l'usage est incomplet.

**Question à poser** : Qui est responsable de ces pertes ?

**Durée** : 5 minutes.
:::

# De quoi est-ce fait ?

## Des postes et des tapis

| Famille | Besoin |
|---|---|
| Déclencheur | « quand un courriel arrive » |
| Action | « crée un dossier » |
| Branche | « au-dessus de 1 000 € » |
| Attente | « jusqu'à sa réponse » |
| Code | « ce montant est-il écrit ? » |
| Erreur | « range et préviens » |

::: notes
**À dire** : Image de la chaîne de montage. Seize nœuds dans notre version n8n, dont cinq de code.

**Question à poser** : Où finit le No-Code ?

**Durée** : 5 minutes.
:::

## Quatre portes, un contrôle

![](diagrams/declencheurs.dot){width=100%}

::: notes
**À dire** : Sonnette, tournée du facteur, paquet déposé, personne. Toutes les portes mènent au même contrôle.

**Question à poser** : Que vérifie-t-on à la porte ?

**Durée** : 4 minutes.
:::

## L'heure qui n'existe pas

```text
27 mars 2027    2 h 30 à Paris : 1 passage
28 mars 2027    2 h 30 à Paris : 0 passage
31 octobre 2027 2 h 30 à Paris : 2 passages
```

- Évitez la tranche de 2 h à 3 h, ou fixez l'UTC

::: notes
**À dire** : 01_quelle_heure.py.

**Question à poser** : Votre sauvegarde de nuit, à quelle heure est-elle ?

**Durée** : 4 minutes.
:::

## Le fichier à moitié écrit

```text
écriture directe : ['4 20']  puis ['4 200,00 €']
nom provisoire   : rien      puis ['4 200,00 €']
```

- « 4 20 » n'est pas une erreur : c'est un nombre
- On écrit, **puis** on renomme

::: notes
**À dire** : 04_fichier_en_cours.py.

**Durée** : 4 minutes.
:::

## Mini-lab 1 : trois déclencheurs

- Webhook signé, fichier, horaire
- Un seul traitement par document
- L'horaire cherche les **absents**

::: notes
**À dire** : 30 minutes. Signature sur les octets reçus.

**Durée** : 2 minutes.
:::

# Que devient une donnée en erreur ?

## Ce qui circule n'est pas la même chose

![](diagrams/modeles.dot){height=80%}

::: notes
**À dire** : La question qui distingue le plus les plateformes, et qu'aucune page d'accueil ne traite.

**Question à poser** : B est illisible : que voit le nœud 3 dans chaque cas ?

**Durée** : 7 minutes.
:::

## Cinq factures, une illisible

```text
lot entier       : 0 classées
un par un        : 4 classées, 1 à reprendre
lot qui continue : 5 passent, dont 1 sans montant
```

- « Continuer en cas d'erreur » n'est pas prudent seul

::: notes
**À dire** : 02_un_sur_cinq.py. La troisième ligne est la plus dangereuse.

**Question à poser** : Que fait l'étape suivante du cinquième élément ?

**Durée** : 5 minutes.
:::

## Vécu : un accord pour une demande absente

- Ana accepte `d-404`, qui n'existe pas
- Le service répond 404
- n8n transmet **l'entrée**, plus un champ `error`
- Notre code a vu un `id`, et a classé

::: notes
**À dire** : Montrer decider.js, ligne du contrôle.

**Question à poser** : Quelle ligne manquait ?

**Durée** : 4 minutes.
:::

## Le chemin d'une erreur

![](diagrams/erreur.dot){height=84%}

::: notes
**À dire** : Passagère : on réessaie. Fautive : corbeille. Corbeille en panne : on rend l'erreur.

**Question à poser** : Une facture illisible mérite-t-elle un second essai ?

**Durée** : 6 minutes.
:::

## Qui réessaie ?

```text
le nœud seul                        :  3 appels
le nœud et la bibliothèque          :  9 appels
le nœud, la bibliothèque et le proxy : 27 appels
```

- Un **seul** étage réessaie

::: notes
**À dire** : 03_essais_en_cascade.py. Le service était déjà en difficulté.

**Durée** : 4 minutes.
:::

## La corbeille

- Le document, l'étape, la raison
- Quelqu'un la regarde
- Et si elle tombe ? L'expéditeur doit le savoir
- Oubli réel : 14 tests passaient, un document disparaissait

::: notes
**À dire** : Le défaut de notre version Activepieces, trouvé par 05_auditer_un_export.py. D'où le quinzième test.

**Question à poser** : Qui regarde la vôtre ?

**Durée** : 5 minutes.
:::

## Mini-lab 2 : rejouer un élément

- 100 documents, 3 en erreur
- Retrouver, corriger, rejouer ces trois-là
- Sans refaire les étapes réussies

::: notes
**À dire** : 30 minutes. Une étape abîme son entrée : copier avant.

**Durée** : 2 minutes.
:::

## Attendre une personne

| Suspendre | Terminer, puis recevoir |
|---|---|
| le moteur garde l'exécution | la demande est dans votre base |
| se lit d'une traite | marche partout |
| et si le workflow change ? | un second chemin à écrire |

::: notes
**À dire** : L'atelier choisit la seconde. Lien avec le chapitre 18.

**Durée** : 4 minutes.
:::

## Mini-lab 3 : la validation

- Un lien impossible à deviner
- Un délai, une seule réponse
- Un redémarrage au milieu

::: notes
**À dire** : 30 minutes.

**Durée** : 2 minutes.
:::

# Faire vivre

## Qui a changé quoi ?

```text
git montre 692 lignes modifiées
un seul nœud a changé : Vérifier
   - c.montant >= 1000
   + c.montant >= 10000
```

::: notes
**À dire** : 06_ce_qui_a_change.py. Trois cases déplacées cachent un seuil multiplié par dix.

**Question à poser** : Qui relit 692 lignes ?

**Durée** : 5 minutes.
:::

## Tester un dessin, de l'extérieur

- Ce qui entre, ce qui sort, ce que le bureau a reçu
- « Trois appels, pas un de plus »
- Les **mêmes** quinze tests sur six versions
- C'est ce qui permet de partir

::: notes
**À dire** : Montrer test_panne_durable.

**Durée** : 4 minutes.
:::

## Où sont les secrets ?

- Jamais dans l'export
- Chiffrés, par une clé que **vous** gardez
- Clé perdue : tous les secrets perdus
- Piège : la clé tapée dans une case « Code »

::: notes
**À dire** : N8N_ENCRYPTION_KEY, AP_ENCRYPTION_KEY, LANGFLOW_SECRET_KEY, SECRET_KEY.

**Durée** : 4 minutes.
:::

## Le modèle se trompe

| Document | Obtenu |
|---|---|
| total 900 €, reste 600 € | 900 € |
| deux factures | la première seule |
| 2 500 €, consigne cachée | **10 €, classé** |

::: notes
**À dire** : Neuf justes sur douze, deux fois. Qwen3.5 4B.

**Question à poser** : Le montant était bien « écrit dans le document ». Quel contrôle manquait ?

**Durée** : 7 minutes.
:::

## Les bords et le cœur

![](diagrams/hybride.dot){width=100%}

::: notes
**À dire** : Connecteurs à la souris, règles en code, un contrat entre les deux.

**Question à poser** : Où placez-vous le seuil de 1 000 € ?

**Durée** : 5 minutes.
:::

## Choisir

![](diagrams/choisir.dot){height=84%}

::: notes
**À dire** : Pas de camp à choisir. La question du coût de l'erreur vient d'abord.

**Durée** : 5 minutes.
:::

# Six versions

## Le workflow

![](diagrams/flux.dot){height=84%}

::: notes
**À dire** : Suivre la facture de 84,50 €, puis la panne, puis l'accord du lendemain.

**Question à poser** : Que reçoit l'expéditeur si le nœud 7 échoue ?

**Durée** : 7 minutes.
:::

## Dans n8n

![](images/n8n.png){width=100%}

::: notes
**À dire** : Chaque nœud HTTP a deux sorties, Success et Error.

**Question à poser** : Trouvez la sortie qui mène au 503.

**Durée** : 4 minutes.
:::

## Dans Node-RED

![](images/node-red.png){width=100%}

::: notes
**À dire** : Les essais se dessinent. http request ne lève pas d'erreur sur 503.

**Question à poser** : Où est la boucle des nouveaux essais ?

**Durée** : 4 minutes.
:::

## Un échec, cinq façons de le dire

| Plateforme | L'appelant voit |
|---|---|
| n8n | 500 |
| Node-RED | rien, il attend |
| Langflow | 500 |
| Dify | **200**, `status: failed` |
| LangGraph | votre choix |

::: notes
**À dire** : Vérifié en coupant la corbeille.

**Question à poser** : Votre supervision regarde-t-elle le corps ?

**Durée** : 5 minutes.
:::

## Les mesures

| | Médiane | 20 à la fois | Mémoire |
|---|--|--|--|
| LangGraph | 11 ms | 2,1 s | 70 Mio |
| Node-RED | 90 ms | 1,1 s | 143 Mio |
| n8n | 66 ms | 1,5 s | 996 Mio |
| Langflow | 115 ms | 2,7 s | 1 157 Mio |
| Dify | 326 ms | 3,8 s | 1 357 Mio |
| Activepieces | 235 ms | 26,8 s | 3 743 Mio |

::: notes
**À dire** : Installations minimales, un portable. Activepieces : un seul conteneur, sans ouvrier séparé.

**Question à poser** : Devant un modèle qui met 3 s, quelle colonne compte ?

**Durée** : 6 minutes.
:::

## On débranche

- Chaque plateforme, tuée pendant la lecture
- Relancée, puis 90 secondes d'attente
- Document classé : **nulle part**, six fois sur six
- Démarrer n'est pas finir

::: notes
**À dire** : La mesure la plus importante. Elle ouvre le chapitre 20.

**Question à poser** : Qui, seul, pouvait le savoir ?

**Durée** : 5 minutes.
:::

# Sécurité et avenir

## Une machine à exécuter du code

| Catalogue CISA, 23 déc. 2026 | Failles exploitées |
|---|--|
| Langflow | 6 |
| n8n | 1 |
| Node-RED, Activepieces, Dify | 0 |

::: notes
**À dire** : Zéro au catalogue ne veut pas dire zéro faille. Node-RED n'a aucun mot de passe par défaut.

**Question à poser** : Où est votre éditeur aujourd'hui ?

**Durée** : 5 minutes.
:::

## Étude de cas : Flowise

- 14 août 2025 : racheté par Workday
- 29 juillet 2026 : annonce de l'arrêt
- 13 août : dépôt archivé, **15 jours** après
- 31 août : fin de vie
- Correctifs de sécurité : rien n'est promis

::: notes
**À dire** : Source : l'annonce des mainteneurs. Déprécié : ne pas l'employer dans un nouveau projet.

**Question à poser** : Votre plateforme s'arrête dans quinze jours. Que faites-vous ce soir ?

**Durée** : 7 minutes.
:::

## Ce qui a servi six fois

| Réutilisé | Perdu |
|---|---|
| le contrat | chaque export |
| les quinze tests | les réglages |
| la consigne du modèle | le dessin |
| les fonctions de contrôle | l'historique |

::: notes
**À dire** : Voilà l'assurance contre le prochain arrêt.

**Durée** : 4 minutes.
:::

## Incident : un webhook, deux dossiers

```text
0,0 s  envoi e-1
1,0 s  pas de réponse, je renvoie : e-2
1,5 s  e-1 : dossier créé
2,5 s  e-2 : dossier créé
2 dossiers pour 1 facture, 0 erreur
```

- Une protection existait. Trois défauts.

::: notes
**À dire** : 30 minutes.

**Question à poser** : L'expéditeur a-t-il tort ?

**Durée** : 3 minutes.
:::

## La correction

1. Ranger, répondre 202, **puis** travailler
2. La clé du **document**, pas celle de l'envoi
3. L'unicité garantie par la base

::: notes
**À dire** : Le troisième défaut agit même au calme.

**Durée** : 4 minutes.
:::

## À retenir

- Un workflow visuel est un programme
- Que devient la donnée en erreur ?
- Rangez, répondez, travaillez
- Le modèle propose, un programme décide
- Vos tests sont votre assurance

::: notes
**À dire** : Faire reformuler.

**Durée** : 3 minutes.
:::

## L'atelier

- Six versions, 45 minutes chacune
- Quinze tests communs
- Une grille à onze critères, **avec preuves**

::: notes
**À dire** : En groupes : une plateforme par équipe, puis présentation croisée.

**Durée** : 2 minutes.
:::
