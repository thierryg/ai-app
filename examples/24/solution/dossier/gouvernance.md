# Qui décide, et quand ?

Une petite plateforme, quatre rôles. Une même personne peut en tenir deux, **jamais** « construire » et « relire » sur le même changement.

| Rôle | Fait | Ne fait pas |
|---|---|---|
| Chef de projet | tient le registre, accepte les risques de gravité 1 à 3 | se relire seul |
| Responsable de l'exploitation | approuve les actions, sait tout arrêter | modifier une consigne |
| Responsable qualité | joue les preuves, signe la porte | accepter un risque |
| Direction | accepte la gravité 4, ferme un système | lire du code |

| Événement | Geste | Délai |
|---|---|---|
| Nouveau système, ou nouvel usage | classer, écrire, signer **avant** la première donnée réelle | avant |
| Consigne, modèle ou outil modifié | la porte se ferme ; relire les risques du système ; signer | dans la livraison |
| Chaque trimestre | revue de trente minutes : échéances, incidents, risques nouveaux | 30 min |
| Incident avec données personnelles | contenir, écrire, prévenir la protection des données | tout de suite ; l'autorité sous 72 h si un risque existe |
| Fin de service | effacer les données, garder le dossier | un mois |

**Arrêter.** `docker compose stop` coupe l'assistant. Le service lui-même continue sans lui : personne n'en dépend pour travailler. Répété le premier lundi de chaque trimestre.
