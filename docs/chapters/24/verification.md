Durée : 1 heure. QCM 15 minutes, questions ouvertes 15 minutes, code, diagnostic et conception 30 minutes. Total : 20 points. Les textes de loi sont autorisés.

# QCM

Une seule bonne réponse par question, 0,4 point chacune.

**1.** Quel texte impose de signaler une fuite de données personnelles en 72 heures ? *(objectif : connaître)*

- A. Le règlement sur l'IA
- B. ISO/IEC 27001
- C. Le RGPD
- D. Le cadre du NIST

**2.** Que prouve un certificat ISO/IEC 42001 ? *(objectif : connaître)*

- A. Une organisation suit une méthode de gestion de l'IA, sur un périmètre donné
- B. Le modèle ne se trompe pas
- C. Le système respecte le règlement sur l'IA
- D. Les données sont hébergées en Europe

**3.** Que classe le règlement sur l'IA ? *(objectif : expliquer)*

- A. La taille des modèles
- B. Les entreprises
- C. Les langages de programmation
- D. Les usages

**4.** Un outil lit des CV et prédit « le poste le plus adapté ». Un recruteur décide. Quelle classe ? *(objectif : expliquer)*

- A. Minimal, car un humain décide
- B. Haut risque : il évalue des candidats
- C. Transparence seulement
- D. Exception de l'article 6(3), car la tâche est étroite

**5.** Une entreprise achète un logiciel qui déduit l'humeur de ses salariés. Ils ont signé un accord. *(objectif : expliquer)*

- A. Autorisé, puisqu'ils sont d'accord
- B. Autorisé si le logiciel est certifié
- C. Interdit, sauf raison médicale ou de sécurité
- D. Haut risque à partir de décembre 2027

**6.** Le registre dit : « Responsable : l'équipe ». Pourquoi est-ce un écart ? *(objectif : développer)*

- A. Personne en particulier ne répondra
- B. Il faut le nom d'un avocat
- C. L'équipe est trop petite
- D. Le mot est trop court

**7.** Quelle preuve choisir pour « les secrets sont masqués » ? *(objectif : développer)*

- A. La phrase « contrôlé régulièrement »
- B. Le nom du fournisseur
- C. Une capture d'écran de l'an dernier
- D. Un test qui se joue à chaque livraison

**8.** Après une demande d'effacement, une sauvegarde est restaurée. Que faut-il faire ? *(objectif : développer)*

- A. Rien, la demande est traitée
- B. Rejouer les effacements déjà demandés
- C. Interdire les sauvegardes
- D. Demander à la personne d'écrire de nouveau

**9.** Le journal montre 500 validations humaines et aucun désaccord. *(objectif : diagnostiquer)*

- A. La machine est parfaite
- B. Il faut supprimer le journal
- C. Le contrôle humain est peut-être un tampon : regarder les durées
- D. Il faut embaucher un second validateur

**10.** Comment ordonner les risques ? *(objectif : concevoir)*

- A. D'abord ceux qui blessent gravement quelqu'un, même rares
- B. Par ordre alphabétique
- C. Seulement par probabilité
- D. D'abord ceux qui coûtent cher à l'entreprise

# Questions ouvertes

**11.** (1,5 point) « Nous attendons décembre 2027 pour nous occuper du haut risque. » Donnez deux raisons de ne pas attendre.

**12.** (1,5 point) Quelle est la différence entre un fournisseur et un déployeur ? Comment un déployeur devient-il fournisseur sans l'avoir voulu ? Un exemple.

**13.** (1,5 point) « Notre modèle a 95 % de bonnes réponses. » Quelles deux questions posez-vous avant de conclure ?

**14.** (1,5 point) Pourquoi une signature doit-elle porter sur des fichiers, et pas seulement sur le dossier ? Quel risque prend-on si l'on surveille trop de fichiers ?

# Exercice de code

**15.** (4 points) Écrivez `examiner(decisions)`. *(objectif : développer)*

`decisions` est une liste de dictionnaires : `groupe` (texte), `machine` et `humain` (`"garder"` ou `"refuser"`), `secondes` (nombre). Rendez un dictionnaire :

- `"alertes"` : une liste, dans cet ordre, qui peut contenir
  - `"tampon"` si la durée médiane est inférieure à 20 secondes, **ou** si, sur 30 décisions au moins, l'humain a toujours suivi la machine ;
  - `"écart"` si, entre deux groupes d'au moins 10 personnes, le taux de refus **final** diffère de plus de 0,2 ;
- `"petits"` : la liste triée des groupes de moins de 10 personnes, sur lesquels on ne conclut pas.

Une liste vide rend `{"alertes": ["aucune donnée"], "petits": []}`. L'absence de données n'est jamais une bonne nouvelle.

# Diagnostic

**16.** (3 points) Une banque **fictive** vous montre ce registre. *(objectif : diagnostiquer)*

```text
Système          Score de crédit des particuliers
Rôle             déployeur (développé par notre filiale, vendu sous notre nom)
Classe           exception, article 6(3)
Justification    un conseiller décide toujours
Responsable      comité IA
Conservation     illimitée, « pour améliorer le modèle »
Dernière mesure  92 % de bonnes réponses, sur l'ensemble des clients
Prochaine revue  2026-03-31
```

1. Trouvez quatre écarts. Pour chacun, dites quel texte ou quelle règle est en cause.
2. Lequel traitez-vous d'abord, et par quel geste concret, cette semaine ?

# Conception

**17.** (3 points) Une mairie de 20 000 habitants veut un assistant qui répond aux questions sur l'état civil, les écoles et les aides sociales. Un élu propose qu'il « indique aussi si la personne a droit à l'aide ». Concevez une gouvernance **proportionnée** : les systèmes et leur classe, trois rôles, deux risques avec leur preuve, le calendrier des revues, et votre réponse à l'élu. *(objectif : concevoir)*
