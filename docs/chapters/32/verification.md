Durée : 1 heure. QCM 15 minutes, questions ouvertes 15 minutes, code, diagnostic et conception 30 minutes. Total : 20 points. La documentation est autorisée.

# QCM

Une seule bonne réponse par question, 0,4 point chacune.

**1.** Pour compter les voitures sur une caméra fixe, jour et nuit, on essaie d'abord : *(objectif : connaître)*

- A. un modèle de diffusion
- B. un grand modèle de vision et langage
- C. un détecteur d'objets
- D. un modèle de transcription

**2.** Un modèle de diffusion fabrique une image : *(objectif : connaître)*

- A. en partant du bruit, qu'il nettoie par étapes
- B. en collant des morceaux de photos
- C. en écrivant les points un par un, de gauche à droite
- D. en cherchant l'image la plus proche sur Internet

**3.** Une image de 640 x 480, avec des carreaux de 32 points, donne environ : *(objectif : expliquer)*

- A. 30 jetons
- B. 1 000 jetons
- C. 9 600 jetons
- D. 300 jetons

**4.** Une page de 2 480 x 3 508 est envoyée. Le serveur compte 2 000 jetons. *(objectif : expliquer)*

- A. Le modèle a lu une page sur quatre
- B. L'image a été réduite avant la lecture
- C. La page est presque vide
- D. Le compte est faux

**5.** Un assistant a été coupé au milieu de sa deuxième phrase. Sa mémoire contient : *(objectif : développer)*

- A. la réponse entière, pour la reprendre
- B. rien
- C. la première phrase, et le début de la deuxième
- D. la première phrase et la deuxième, entières

**6.** Pour réduire l'attente du premier son, sans changer de modèle : *(objectif : développer)*

- A. attendre la réponse complète, plus propre
- B. parler dès la première phrase prête
- C. baisser le volume
- D. augmenter le silence attendu

**7.** La transcription donne une belle phrase anglaise. L'appel était en français. *(objectif : diagnostiquer)*

- A. La personne parlait anglais
- B. Le micro est cassé
- C. Le modèle est trop grand
- D. La langue est mal réglée

**8.** L'assistant s'arrête seul après chaque premier mot. *(objectif : diagnostiquer)*

- A. Il entend sa propre voix dans le micro
- B. Le modèle est trop lent
- C. La question était trop longue
- D. La voix de synthèse est féminine

**9.** On veut imiter la voix d'une collègue pour un répondeur. Il faut : *(objectif : concevoir)*

- A. rien, elle est salariée
- B. prévenir le service informatique
- C. changer un peu la voix
- D. son accord écrit, pour cet usage, qu'elle peut retirer

**10.** Une photo porte une étiquette C2PA valable. Cela prouve : *(objectif : concevoir)*

- A. que la scène est vraie
- B. qui a signé son histoire, et qu'elle n'a pas changé depuis
- C. qu'aucune IA n'a servi
- D. que la photo est libre de droits

# Questions ouvertes

1,5 point chacune.

**11.** Expliquez à une personne qui n'est pas du métier comment une image entre dans un modèle de langage. Donnez un calcul, et une conséquence pratique.

**12.** Pourquoi un modèle de transcription écrit-il parfois des phrases quand personne ne parle ? Citez deux protections.

**13.** Un fournisseur annonce « 95 % de mots justes ». Donnez deux raisons de ne pas s'en contenter pour une commande au restaurant, et la mesure que vous demanderiez.

**14.** Citez les étapes entre la fin d'une question orale et le premier son de la réponse. Laquelle dépend d'un réglage, et pas d'un calcul ? Que perd-on à la réduire ?

# Exercice de code

**15.** (4 points) Écrivez `controler(lignes, total)`. Chaque ligne est un tuple `(quantite, prix, montant)` lu sur une facture par un modèle. Un nombre illisible vaut `None`. La fonction rend la liste des reproches, vide si tout va bien :

- `"ligne 2 illisible"` si un des trois nombres manque ;
- `"ligne 2 fausse"` si quantité x prix ne donne pas le montant, à un centime près ;
- `"total illisible"`, ou `"total faux"` si la somme des montants n'est pas le total.

Ne jugez pas le total faux si un montant manque : on ne peut pas savoir. Les lignes sont numérotées à partir de 1.

# Diagnostic

**16.** (3 points) Voici le journal d'un assistant vocal. La personne est partie en colère.

```text
12,00 s  dire        phrase 1 : « Le parking ferme à minuit. »
12,40 s  lecture     phrase 1, début
12,62 s  taire       entendu : « Le »
12,62 s  ecouter
13,40 s  ignorer     trop court
19,00 s  ecouter
19,90 s  transcrire
20,60 s  demander    « Allô ? Il y a quelqu'un ? »
```

Que s'est-il passé entre 12,62 et 19 secondes ? Quels deux réglages se contredisent ? Proposez deux corrections.

# Conception

**17.** (3 points) Une mairie veut un répondeur vocal qui prend les rendez-vous. Donnez : ce que la personne entend en premier, deux données que vous ne garderez pas, la façon de vérifier un rendez-vous avant de l'écrire, la sortie vers une personne, et une mesure **par groupe** que vous suivrez.
