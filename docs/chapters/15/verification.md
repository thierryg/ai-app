Durée : 1 heure. QCM 15 minutes, questions ouvertes 15 minutes, code, diagnostic et conception 30 minutes. Total : 20 points.

# QCM

Une seule bonne réponse par question, 0,4 point chacune.

**1.** Quelle donnée perd son intérêt à la fin d'une mission ? *(objectif : connaître)*

- A. une préférence
- B. un fait daté
- C. l'état
- D. une procédure

**2.** « Le 12 mars, la purge a échoué » relève de la mémoire : *(objectif : connaître)*

- A. épisodique
- B. sémantique
- C. procédurale
- D. vive

**3.** Un graphe temporel ajoute à chaque relation : *(objectif : connaître)*

- A. un poids
- B. une période de validité
- C. un vecteur
- D. un mot de passe

**4.** Pourquoi un modèle « se souvient-il » de votre prénom ? *(objectif : expliquer)*

- A. il l'a appris pendant la conversation
- B. il garde une session ouverte
- C. il l'a déduit
- D. votre programme le lui renvoie

**5.** Un programme meurt après l'intention et avant le résultat. L'effet a-t-il eu lieu ? *(objectif : expliquer)*

- A. oui
- B. non
- C. il ne peut pas le savoir seul
- D. cela dépend du modèle

**6.** À la reprise d'une étape douteuse, la clé envoyée à l'outil est : *(objectif : développer)*

- A. la même
- B. une nouvelle
- C. vide
- D. l'heure

**7.** L'assistant répond avec l'ancienne adresse. La table contient deux lignes sans date de fin : « ville » et « lieu de travail ». La cause ? *(objectif : diagnostiquer)*

- A. la fenêtre est trop petite
- B. deux sujets pour un même fait
- C. le disque est plein
- D. la température est trop haute

**8.** Un mélange entre clients n'apparaît qu'aux heures de pointe. Que cherchez-vous d'abord ? *(objectif : diagnostiquer)*

- A. un modèle trop petit
- B. une consigne ambiguë
- C. un index vectoriel périmé
- D. une identité partagée entre demandes simultanées

**9.** Après `DELETE`, la requête rend zéro ligne. Que sait-on ? *(objectif : diagnostiquer)*

- A. les lignes ne sont plus visibles en SQL
- B. les octets ont disparu
- C. les sauvegardes sont propres
- D. le fournisseur du modèle a effacé aussi

**10.** Que faire d'un résumé qui mêle trois personnes, quand l'une demande l'effacement ? *(objectif : concevoir)*

- A. remplacer son nom par une étoile
- B. ne rien faire
- C. le supprimer, puis le refaire sans elle
- D. demander au modèle s'il parle d'elle

# Questions ouvertes

**11.** Classez en état, contexte ou mémoire, et donnez une durée de conservation : le numéro d'étape d'une réparation ; la langue préférée ; les 300 lignes d'un journal lues par un outil. *(1,5 point, objectif : connaître)*

**12.** Dessinez et annotez le trajet d'une question : où interviennent la base, le programme et le modèle ? *(1,5 point, objectif : expliquer)*

**13.** Toute la conversation tient dans le contexte, dates comprises. Le modèle se trompe pourtant sur une question au passé. Pourquoi, et que faites-vous ? *(1,5 point, objectif : diagnostiquer)*

**14.** Votre outil de paiement n'accepte aucune clé d'idempotence. Donnez deux façons de reprendre sans payer deux fois. *(1,5 point, objectif : développer)*

# Exercice de code

**15.** Écrivez une classe `Faits`, sans base de données. *(4 points, objectif : développer)*

- `retenir(qui, sujet, valeur, jour)` : ferme le fait en cours et ouvre le nouveau. Redire la même valeur ne change rien. Les jours arrivent dans l'ordre.
- `le(qui, sujet, jour)` : la valeur vraie ce jour-là, ou `None`.
- `effacer(qui)` : retire la personne, et rend le nombre de faits effacés.

# Diagnostic

**16.** Bob ouvre l'assistant et lit : « Bonjour Alice, votre serveur est vega. » Voici le journal. *(3 points, objectif : diagnostiquer)*

```text
10:02:11.120  qui=alice  cache=absent   cle="quel est mon serveur ?"  faits=1
10:02:11.840  qui=alice  reponse="Bonjour Alice, votre serveur est vega."
10:07:45.010  qui=bob    cache=present  cle="quel est mon serveur ?"  faits=0
10:07:45.012  qui=bob    reponse="Bonjour Alice, votre serveur est vega."
```

Quelle est la cause ? Citez les deux indices qui le prouvent. Pourquoi n'est-ce **pas** l'incident du chapitre ? Donnez la correction, et le contrôle qui arrêterait la prochaine faute du même genre.

# Conception

**17.** Un cabinet médical veut un assistant qui se souvient des préférences de rendez-vous de ses patients. Écrivez la politique de rétention : ce que l'on garde, ce que l'on refuse de noter, les durées, qui peut lire, comment un patient voit et corrige. Puis décrivez l'effacement, sauvegardes comprises, et sa preuve. *(3 points, objectif : concevoir)*
