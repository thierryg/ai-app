# Le problème

## « Choisissez un agent IA d'ici vendredi »

- Une liste de cent cinquante noms
- Des produits qui ne se comparent pas
- Une partie est déjà fausse

::: notes
**À dire** : Raconter la situation, puis demander qui a déjà reçu une liste de ce genre.

**Question à poser** : OpenAI, LangGraph et Ollama sont-ils concurrents ?

**Durée** : 3 minutes.
:::

## Quatre vérifications, quatre surprises

- **AutoGen** : dépôt archivé
- **Windsurf** : l'adresse mène à Devin Desktop
- **Continue** : racheté par Cursor
- **NeMo Agent Toolkit** : fin de vie

Relevé du 23 décembre 2026

::: notes
**À dire** : Insister sur la date. Ces faits changeront encore.

**Question à poser** : Comment sauriez-vous qu'une de ces lignes est devenue fausse ?

**Durée** : 3 minutes.
:::

## Objectif : choisir sans se retrouver piégé

- Ranger les acteurs par couche
- Lire les formats d'API
- Vérifier au lieu de croire
- Choisir avec méthode
- Préparer la sortie

::: notes
**À dire** : Relier chaque point à une séance.

**Durée** : 2 minutes.
:::

# Quatre couches

## Modèle, plateforme, agent, infrastructure

![](diagrams/couches.dot){height=66%}

::: notes
**À dire** : Lire de haut en bas. Moteur, chaîne de montage, taxi, route.

**Question à poser** : Où placez-vous votre outil préféré ?

**Durée** : 5 minutes.
:::

## Quatre tests rapides

| Couche | Test |
|------|------------|
| Fournisseur | a-t-il entraîné le modèle ? |
| Plateforme | peut-on y construire son agent ? |
| Agent | l'utilise-t-on sans rien construire ? |
| Infrastructure | les autres s'y appuient-elles ? |

::: notes
**À dire** : Appliquer les tests à quatre noms donnés par la salle.

**Erreur fréquente** : attribuer une seule couche à chaque produit.

**Durée** : 4 minutes.
:::

## Le fournisseur ne fait que répondre

```{include="examples/34/exemples-cours/02_trois_couches.py" lignes="5-12"}
```

::: notes
**À dire** : Il demande un outil, mais n'exécute rien.

**Question à poser** : Où est l'appel réel de l'outil dans ce code ?

**Durée** : 3 minutes.
:::

## La plateforme possède la boucle

```{include="examples/34/exemples-cours/02_trois_couches.py" lignes="15-24"}
```

::: notes
**À dire** : Montrer la ligne `outils[...]` : l'exécution est ici, donc les contrôles aussi.

**Question à poser** : Que se passe-t-il sans `tours_max` ?

**Durée** : 4 minutes.
:::

## L'agent est un réglage

```{include="examples/34/exemples-cours/02_trois_couches.py" lignes="28-31"}
```

::: notes
**À dire** : Un but, des outils choisis. Rien de plus.

**Question à poser** : Quel outil refuseriez-vous à cet agent ?

**Durée** : 3 minutes.
:::

## Une question, un outil, une réponse

![](diagrams/boucle.puml){height=70%}

::: notes
**À dire** : Suivre les flèches une à une.

**Question à poser** : Un outil supprime un fichier par erreur : quelle couche contrôle ?

**Durée** : 4 minutes.
:::

## Mini-lab 1 : classer des produits

- Dossier `mini-labs/1-couches`
- Trois faits observables par produit
- Six tests à faire passer
- Durée : 30 minutes

::: notes
**À dire** : Rappeler que les couches se cumulent.

**Erreur fréquente** : se fier au nom du produit.

**Durée** : 2 minutes.
:::

# Un nom, plusieurs couches

## « Nous utilisons OpenAI » ne dit presque rien

- L'API, facturée au jeton ?
- L'assistant ChatGPT, par abonnement ?
- L'agent Codex, avec accès au code ?
- Le framework Agents SDK ?

::: notes
**À dire** : Données, prix et contrat changent à chaque fois.

**Question à poser** : Quelle information manque pour rédiger un contrat ?

**Durée** : 3 minutes.
:::

## Les grands éditeurs occupent tout l'espace

| Éditeur | Fournisseur | Plateforme | Agent |
|------|------|------|------|
| Anthropic | Claude | Claude Agent SDK | Claude Code |
| OpenAI | API OpenAI | Agents SDK | Codex, ChatGPT |
| Google | Gemini | ADK | Antigravity, Jules |
| Alibaba | Qwen | Qwen-Agent | Qwen Code |

::: notes
**À dire** : Celui qui possède l'agent choisit le modèle : voilà la raison.

**Question à poser** : Pourquoi un fournisseur propose-t-il son propre agent ?

**Durée** : 4 minutes.
:::

## « Ouvert » a trois sens

| Terme | Vous recevez |
|------|------------|
| Code ouvert | le code, sous licence libre |
| Poids ouverts | les paramètres du modèle |
| Source disponible | le code, avec des restrictions |

::: notes
**À dire** : Un éditeur peut changer de stratégie : Llama, puis Muse Spark.

**Erreur fréquente** : croire que les poids ouverts donnent accès aux données d'entraînement.

**Durée** : 3 minutes.
:::

# Les formats d'API

## La même demande, deux formats

```{include="examples/34/exemples-cours/03_deux_dialectes.py" lignes="4-11"}
```

::: notes
**À dire** : Chercher la différence sur les arguments : chaîne ou objet.

**Question à poser** : Quel format demande un `json.loads` ?

**Durée** : 4 minutes.
:::

## Ce qui change entre les deux

| Élément | Chat Completions | Messages |
|------|--------|--------|
| Consigne | message `system` | champ `system` |
| Longueur | facultative | `max_tokens` obligatoire |
| Arguments | chaîne JSON | objet JSON |
| Résultat | message `tool` | bloc `tool_result` |

::: notes
**À dire** : OpenAI recommande désormais Responses pour les nouveaux projets.

**Durée** : 4 minutes.
:::

## Un adaptateur ramène à une forme commune

```{include="examples/34/exemples-cours/03_deux_dialectes.py" lignes="21-24"}
```

::: notes
**À dire** : C'est l'adaptateur du chapitre 02.

**Question à poser** : Que faut-il modifier pour ajouter un troisième format ?

**Durée** : 3 minutes.
:::

## Compatible ne veut pas dire identique

- Même format, autres limites
- Même schéma, obéissance différente
- Même prompt, autre résultat

**Relancez vos évaluations après chaque changement.**

::: notes
**À dire** : Annoncer le chapitre 21.

**Erreur fréquente** : changer de modèle un vendredi sans rien retester.

**Durée** : 3 minutes.
:::

## Mini-lab 2 : traduire un appel d'outil

- Dossier `mini-labs/2-dialectes`
- La consigne sort des messages
- Les résultats simultanés partent ensemble
- Durée : 30 minutes

::: notes
**À dire** : Laisser chercher le regroupement des résultats.

**Durée** : 2 minutes.
:::

# Le paysage

## Fournisseurs de modèles : quatre questions stables

- Les poids sont-ils disponibles ?
- Où sont traitées les données ?
- Quel préavis avant un retrait ?
- Réussit-il *vos* cas ?

::: notes
**À dire** : Renvoyer au tableau du cours pour les noms. Ne pas donner de classement.

**Question à poser** : Pourquoi un classement général ne suffit-il pas ?

**Durée** : 4 minutes.
:::

## Agents généralistes et de recherche

- **Généralistes** : ChatGPT, Manus, Genspark, Lindy
- **Recherche** : Perplexity, Elicit, Consensus, Glean
- Plus l'agent est général, plus ses droits sont larges

::: notes
**À dire** : Manus : rachat par Meta annoncé, puis défait selon la presse.

**Question à poser** : Quel accès donneriez-vous à un agent généraliste ?

**Durée** : 3 minutes.
:::

## Agents de développement : trois formes

- **Dans l'éditeur** : Cursor, Cline, Kiro
- **Dans le terminal** : Claude Code, Codex, Mistral Vibe
- **À distance** : Devin, Jules

::: notes
**À dire** : La catégorie la plus mouvante. Le chapitre 31 les évalue.

**Durée** : 3 minutes.
:::

## Agents d'entreprise : le logiciel décide

- Agentforce, Joule, ServiceNow, Workday, UiPath
- **Force** : accès aux données et aux droits existants
- **Limite** : l'agent ne sort pas du logiciel

::: notes
**À dire** : Moveworks appartient à ServiceNow depuis décembre 2025.

**Question à poser** : Quel logiciel votre entreprise possède-t-elle déjà ?

**Durée** : 3 minutes.
:::

## Voix : un maillon ou la chaîne entière

- **Parole vers texte** : Deepgram, AssemblyAI
- **Texte vers parole** : ElevenLabs, Cartesia
- **Agents complets** : Vapi, Retell AI
- **Frameworks libres** : LiveKit Agents, Pipecat

::: notes
**À dire** : Au téléphone, une seconde de silence se remarque.

**Durée** : 3 minutes.
:::

## Construire : frameworks et plateformes visuelles

- **Frameworks** : LangGraph, CrewAI, Pydantic AI, Agno
- **Visuel** : n8n, Dify, Langflow, Activepieces
- **Archivés** : AutoGen, Flowise

::: notes
**À dire** : Les listes en ligne conseillent encore des projets archivés.

**Erreur fréquente** : suivre un tutoriel sans regarder sa date.

**Durée** : 3 minutes.
:::

## Héberger : chez soi ou ailleurs

- **Chez soi** : Ollama, vLLM, LocalAI, LM Studio
- **GPU à la demande** : Modal, Runpod, Baseten
- **Modèles ouverts servis** : Together AI, Fireworks AI
- **Nuages** : Bedrock AgentCore, Microsoft Foundry

::: notes
**À dire** : Le chapitre 05 mesure, le chapitre 25 déploie.

**Durée** : 3 minutes.
:::

# Vérifier

## Ce que les éditeurs ne disent pas

Sur 30 agents étudiés, AI Agent Index 2025 :

- 25 sans résultat de tests internes de sécurité
- 23 sans test par un tiers
- 4 avec une fiche de sécurité propre à l'agent

::: notes
**À dire** : « Aucun résultat publié » ne veut pas dire « aucun test ».

**Question à poser** : Que demandez-vous au fournisseur, par écrit ?

**Durée** : 4 minutes.
:::

## Les étoiles mesurent le passé

```{include="examples/34/exemples-cours/04_vitalite.py" lignes="7-13"}
```

::: notes
**À dire** : Deux faits comptent : l'archivage et le dernier envoi.

**Question à poser** : Pourquoi un état « inconnu » ?

**Durée** : 4 minutes.
:::

## « Je n'ai pas pu vérifier » est un résultat

| Réponse | Conclusion |
|------|------------|
| 200 | lire les champs |
| 404 | supprimé ou devenu privé |
| 403, 429 | **ne rien conclure** |
| 5xx, silence | **ne rien conclure** |

::: notes
**À dire** : Quota de GitHub sans jeton : 60 requêtes par heure.

**Erreur fréquente** : déclarer morts tous les projets quand le quota est épuisé.

**Durée** : 4 minutes.
:::

## Mini-lab 3 : interpréter la forge

- Dossier `mini-labs/3-vitalite`
- Dépôt déplacé, quota, panne, corps inattendu
- Sept tests
- Durée : 30 minutes

::: notes
**À dire** : 

**Durée** : 2 minutes.
:::

## Un modèle distant sera retiré un jour

![](diagrams/cycle-vie.puml){width=100%}

::: notes
**À dire** : Anthropic annonce au moins 60 jours de préavis. Chaque fournisseur a sa règle.

**Question à poser** : Où lisez-vous le préavis de votre fournisseur ?

**Durée** : 4 minutes.
:::

## Incident : retiré pendant la nuit

```text
23 h 59 : [assistant-4] réponse à « bonjour »
00 h 01 : Le service est surchargé, réessayez plus tard.
appels émis : 3
```

- La page d'état du fournisseur est verte
- Quelle erreur le programme cache-t-il ?

::: notes
**À dire** : Laisser chercher 30 minutes, dossier `incident`.

**Question à poser** : Pourquoi trois essais étaient-ils inutiles ?

**Durée** : 3 minutes.
:::

# Choisir

## Une direction, pas un nom

![](diagrams/choix.dot){width=100%}

::: notes
**À dire** : Faire suivre le schéma avec un besoin de la salle.

**Durée** : 4 minutes.
:::

## 1. Éliminer, 2. noter

```text
A : note 4.4  retenu
B : note 4.0  retenu
C : note 5.0  projet archivé
D : note 4.5  données hors de l'entreprise
```

**La meilleure note est éliminée.**

::: notes
**À dire** : Calculer 44 / 10 au tableau.

**Question à poser** : Quels critères ne se compensent pas chez vous ?

**Durée** : 4 minutes.
:::

## 3. Douter des poids

```text
variation du poids  -2 -1  0 +1 +2
reprise              A  A  A  A  A   stable
prise_en_main        A  A  A  A  B   FRAGILE
outils               A  A  A  A  A   stable
```

La vraie question : *l'équipe est-elle débutante ?*

::: notes
**À dire** : La grille sert à trouver la bonne discussion.

**Erreur fréquente** : fixer les poids après avoir vu les notes.

**Durée** : 4 minutes.
:::

## Trois outils, une seule dépendance

![](diagrams/dependances.dot){height=62%}

::: notes
**À dire** : Personne n'a choisi cette concentration.

**Question à poser** : Que perd-on si le modèle principal disparaît ?

**Durée** : 4 minutes.
:::

## Cinq liens qui vous retiennent

- Le format de l'API
- Les prompts réglés pour un modèle
- Les workflows enfermés dans l'outil
- Les données et l'historique
- Les connecteurs

::: notes
**À dire** : Pour chacun, donner la précaution du cours.

**Question à poser** : Lequel est le plus fort chez vous ?

**Durée** : 3 minutes.
:::

# Le workflow de veille

## Relever, proposer, décider, publier

![](diagrams/workflow.dot){width=100%}

::: notes
**À dire** : Le programme propose, une personne décide.

**Question à poser** : Pourquoi ne pas publier automatiquement ?

**Durée** : 4 minutes.
:::

## Le code de sortie porte le résultat

| Code | Sens |
|----|------------|
| 0 | rien à signaler |
| 1 | changement détecté |
| 2 | mauvais usage |
| 3 | vérification incomplète |

::: notes
**À dire** : Un planificateur décide sans lire le texte.

**Durée** : 3 minutes.
:::

## Une écriture qui ne se casse pas

```{include="examples/34/workflows/veille/veille.py" lignes="25-29"}
```

::: notes
**À dire** : Écrire à côté, puis renommer.

**Question à poser** : Que contient le fichier si la machine s'arrête au milieu ?

**Durée** : 3 minutes.
:::

# Atelier et étude de cas

## Atelier : l'observatoire

- `choisir` : éliminer, noter, expliquer
- `veiller` : comparer au réel
- C, C++23, Go, Rust, Node.js ou Python
- 17 tests communs, sans Internet
- Durée : 3 heures

::: notes
**À dire** : Présenter la fausse forge fournie par les tests.

**Durée** : 3 minutes.
:::

## Gemini CLI : trente jours pour migrer

- **19 mai 2026** : annonce d'Antigravity CLI
- **18 juin 2026** : arrêt pour les particuliers
- Entreprises et clés payantes : accès maintenu
- Plus de 100 000 étoiles, code libre

::: notes
**À dire** : Les faits viennent de l'annonce de Google.

**Question à poser** : Votre plan de sortie tient-il en trente jours ?

**Durée** : 5 minutes.
:::

## Notre outil répond « actif »

- Le dépôt n'est pas archivé
- Le dernier envoi date de la veille
- L'accès des particuliers est pourtant coupé

**Un indicateur ne voit que ce qu'il mesure.**

::: notes
**À dire** : Trois choses s'arrêtent séparément : le code, le modèle, le service.

**Question à poser** : Que faut-il ajouter à la veille ?

**Durée** : 4 minutes.
:::

# Synthèse

## À retenir

- Quatre couches : on compare à l'intérieur d'une couche
- Le modèle demande, la plateforme exécute
- « Non vérifié » n'est ni vivant, ni mort
- Éliminer, noter, puis douter
- Écrire comment partir avant de choisir

::: notes
**À dire** : Faire reformuler chaque point par un étudiant.

**Durée** : 3 minutes.
:::

## La suite : construire un agent soi-même

- Chapitre 13 : architectures d'agents, sans framework
- À préparer : une fiche d'acteur complète
- Travail personnel : 2 heures

::: notes
**À dire** : Annoncer la vérification : une heure.

**Durée** : 2 minutes.
:::
