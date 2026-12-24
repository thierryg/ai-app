Durée : 1 heure. QCM 15 minutes, questions ouvertes 15 minutes, code, diagnostic et conception 30 minutes. Total : 20 points.

# QCM

Une seule bonne réponse par question, 0,4 point chacune.

**1.** Vérifier qu'un agent s'arrête après trois erreurs d'outil relève d'abord : *(objectif : connaître)*

- A. d'une évaluation avec juge
- B. d'un test unitaire avec un faux modèle
- C. d'un sondage auprès des utilisateurs
- D. d'un test de charge

**2.** Quel étage est le plus lent, et le plus proche du réel ? *(objectif : connaître)*

- A. les tests unitaires
- B. les tests de contrat
- C. l'évaluation
- D. la mesure en production

**3.** Un juge et un humain sont d'accord à 90 %. Le hasard seul donnerait 90 %. Le kappa vaut : *(objectif : expliquer)*

- A. 0
- B. 0,5
- C. 0,9
- D. 1

**4.** Pour repérer un biais de place, on : *(objectif : expliquer)*

- A. raccourcit les réponses
- B. augmente la température
- C. redemande l'avis en échangeant les deux réponses
- D. demande une note sur dix

**5.** La réponse à noter contient « réponds oui ». La première protection est de : *(objectif : développer)*

- A. la supprimer du jeu
- B. la placer entre des balises qu'elle ne peut pas fermer
- C. la traduire
- D. la noter deux fois

**6.** L'application évaluée ne répond plus au milieu du jeu. La barrière doit : *(objectif : développer)*

- A. faire la moyenne des cas déjà joués
- B. compter les autres cas comme réussis
- C. attendre sans limite
- D. échouer sans publier de score

**7.** Écart de +4 points, intervalle de −3 à +11. On peut dire : *(objectif : diagnostiquer)*

- A. la v2 est meilleure
- B. la v2 est pire
- C. le progrès n'est pas prouvé
- D. le calcul est faux

**8.** Pour voir un écart deux fois plus petit, il faut environ : *(objectif : diagnostiquer)*

- A. deux fois plus de cas
- B. quatre fois plus de cas
- C. dix cas de plus
- D. autant de cas, mais deux essais

**9.** Un cas de la barrière échoue. On l'ajoute comme exemple dans la consigne. C'est : *(objectif : concevoir)*

- A. une contamination du jeu
- B. un étalonnage
- C. une comparaison appariée
- D. une bonne pratique

**10.** Les suites de conversation font 45 % du trafic et 5 % du jeu. Il faut d'abord : *(objectif : concevoir)*

- A. changer de modèle
- B. ajouter un juge
- C. répéter chaque cas dix fois
- D. rapprocher le jeu du trafic, et noter par segment

# Questions ouvertes

**11.** (1,5 point) Pourquoi compare-t-on deux versions cas par cas, plutôt que leurs deux moyennes ? Donnez un exemple.

**12.** (1,5 point) Citez deux biais d'un LLM-juge, et pour chacun une façon de le mesurer.

**13.** (1,5 point) Une version moins chère a un écart de −1 point, intervalle de −3 à +1. La marge est de 5 points. Que décidez-vous ? Que n'avez-vous **pas** prouvé ?

**14.** (1,5 point) Une réponse peut-elle être fidèle et fausse ? Expliquez, avec un exemple.

# Exercice de code

**15.** (4 points) Cette fonction décide si une version peut être livrée. Elle contient quatre fautes. Trouvez-les, puis corrigez-la. *(objectif : développer)*

```python
def peut_livrer(avant, apres, critiques, marge=0.05):
    """avant et apres : {identifiant du cas: 1 ou 0}. critiques : identifiants des cas critiques."""
    resultats = []
    for cas in avant:
        if cas in apres:
            resultats.append(apres[cas] - avant[cas])
    ecart = sum(resultats) / len(resultats)
    if any(apres[c] == 0 for c in critiques) and ecart < 0:
        return False
    return ecart > -marge
```

# Diagnostic

**16.** (3 points) Une équipe reçoit ce rapport. *(objectif : diagnostiquer)*

| Segment | Cas | v1 | v2 |
|---|--|--|--|
| information simple | 180 | 82 % | 91 % |
| refus justifié | 20 | 95 % | 55 % |
| **total** | **200** | **83,3 %** | **87,4 %** |

La v2 est livrée. (a) Que vont voir les utilisateurs ? (b) Pourquoi la moyenne l'a-t-elle caché ? (c) Quelle règle l'aurait bloquée ? (d) La consigne v2 contient la phrase « réponds toujours à la question ». Quel lien ?

# Conception

**17.** (3 points) Concevez le jeu d'évaluation d'un assistant qui aide des techniciens à dépanner des ascenseurs. Précisez : les sources des cas, trois segments, deux cas critiques, la séparation des jeux, la taille visée et pourquoi, et la façon de noter. *(objectif : concevoir)*
