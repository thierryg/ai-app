---
date: 2026-09-14
equipe: exploitation
---
# Sauvegardes

Ce document décrit les sauvegardes des serveurs de l'Atelier Numérique. Il concerne les bases de données, les fichiers partagés et les configurations.

## Calendrier

| Élément | Fréquence | Heure | Conservation |
|---|---|---|---|
| Base PostgreSQL, complète | chaque dimanche | 1 h 30 | 8 semaines |
| Base PostgreSQL, journaux | en continu | | 14 jours |
| Fichiers partagés | chaque nuit | 2 h 15 | 30 jours |
| Configurations | à chaque changement | | sans limite |

Les sauvegardes du dimanche durent environ 50 minutes. Au-delà de 90 minutes, une alerte part vers l'astreinte.

## Emplacement

Une copie reste sur le serveur `stockage-1`. Une seconde copie, chiffrée, part chaque matin vers le site de Lyon. Aucune sauvegarde n'est écrite sur le disque de la base : c'est la leçon de l'incident du 3 mars 2026.

## Restaurer une base

1. Prévenez l'astreinte et ouvrez un ticket de priorité 1.
2. Choisissez l'instant à retrouver.
3. Lancez la restauration sur un serveur vide, jamais sur la production.

```bash
restaurer --base ventes --instant "2026-09-13 18:00" --cible restauration-1
```

4. Vérifiez le nombre de commandes du jour avec l'équipe concernée.
5. Basculez l'application vers le serveur restauré.

La restauration de la base `ventes` prend environ 40 minutes. Un essai complet a lieu le premier mardi de chaque trimestre.
