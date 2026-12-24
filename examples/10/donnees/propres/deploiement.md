---
date: 2026-10-27
equipe: développement
---
# Mise en production

Une mise en production part d'une étiquette Git. Aucun déploiement n'a lieu le vendredi après 15 h, ni la veille d'un jour férié.

## Étapes

1. La chaîne d'intégration construit et signe l'image.
2. L'image part en préproduction. Les tests de bout en bout durent 12 minutes.
3. Une personne différente de l'auteur approuve.
4. Le déploiement touche 10 % des serveurs pendant 20 minutes.
5. Si le taux d'erreur reste sous 1 %, il s'étend à tous.

## Revenir en arrière

```bash
deployer boutique --version precedente
```

Le retour arrière prend 3 minutes. Il ne demande aucune approbation. Il n'annule pas une migration de base : celles-ci doivent rester compatibles avec la version précédente.

## Correctif urgent

Un correctif urgent saute l'étape des 10 %. Il demande l'accord de l'astreinte et une revue écrite le lendemain.
