---
date: 2026-11-18
equipe: exploitation
---
# Surveillance et alertes

Prometheus relève les mesures toutes les 15 secondes. Grafana les affiche. Les alertes passent par Alertmanager.

## Priorités

| Priorité | Exemple | Qui | Délai de réponse |
|---|---|---|---|
| P1 | boutique inaccessible | astreinte, jour et nuit | 15 minutes |
| P2 | lenteur forte, une fonction en panne | équipe, heures ouvrées | 2 heures |
| P3 | disque à 85 % | équipe | 2 jours |
| P4 | amélioration | planning | sans délai |

## Faire taire une alerte

Une alerte peut être mise en silence pendant une intervention, quatre heures au plus. Indiquez toujours le numéro du ticket. Un silence sans ticket est supprimé.

## Ajouter une alerte

Une alerte doit demander une action. Si personne ne doit rien faire, c'est un tableau de bord, pas une alerte. Chaque alerte contient un lien vers la procédure à suivre.

Les mesures sont gardées 13 mois. Les journaux applicatifs, 30 jours.
