---
date: 2026-03-06
equipe: exploitation
---
# Compte rendu de l'incident du 3 mars 2026

## Résumé

La boutique a été inaccessible pendant 1 h 52, de 8 h 15 à 10 h 07. Environ 640 commandes ont été perdues ou retardées. Aucune donnée n'a été corrompue.

## Chronologie

- **2 h 15** : la sauvegarde des fichiers démarre. Une erreur de configuration la fait écrire dans `/var/lib/postgresql/sauvegardes`.
- **7 h 50** : le disque atteint 92 %. L'alerte part vers un numéro qui n'est plus utilisé.
- **8 h 15** : le disque est plein, PostgreSQL s'arrête.
- **8 h 31** : le support reçoit les premiers appels.
- **9 h 05** : la cause est trouvée.
- **10 h 07** : 42 Go de sauvegardes sont déplacés, la base redémarre.

## Causes

La cause directe est le chemin de sauvegarde. La cause profonde est l'absence de contrôle du numéro d'astreinte.

## Actions

1. Interdire l'écriture de sauvegardes sur le volume de la base. Fait le 5 mars.
2. Tester l'appel de l'astreinte chaque lundi à 10 h. Fait le 9 mars.
3. Ajouter un seuil d'alerte à 75 %. Fait le 12 mars.
