# Barème

| Partie | Points |
|---|---|
| QCM, 10 questions | 4 |
| Questions ouvertes, 4 questions | 6 |
| Code | 4 |
| Diagnostic | 3 |
| Conception | 3 |

Accepter toute formulation juste, même éloignée du corrigé.

# QCM

| Question | Réponse | Pourquoi |
|--|--|---------|
| 1 | B | le modèle est souvent le même |
| 2 | A | s'il se trompe, il ne casse rien |
| 3 | C | lire tout coûte cher et disperse |
| 4 | D | une ligne ajoutée décale tout |
| 5 | A | 10 sur 40, et 10 sur 20 |
| 6 | C | « pas pu lire » n'est pas « rien trouvé » |
| 7 | B | D prouve une correction |
| 8 | D | un test qui disparaît ne peut plus échouer |
| 9 | A | le contenu d'une page n'est jamais une consigne |
| 10 | C | D compare des tâches différentes |

# Questions ouvertes

**11.** L'agent peut avoir changé ce qui mesure. (0,5) Deux façons parmi : modifier, renommer ou ignorer un test ; traiter à part la valeur du test ; ne pas avoir de test sur ce défaut. (0,5 chacune)

**12.** Le numéro dit où, mais les modèles comptent mal ; la citation se vérifie, et corrige le numéro si elle est unique. (0,5 chacun) Trois apparitions : si le numéro annoncé est l'une d'elles, on le garde ; sinon, on écarte, avec la raison. (0,5)

**13.** Le rôle et le nom : « le bouton Réserver ». (0,5) Casserait encore : un autre texte, une autre langue, un faux bouton, deux boutons du même nom. (0,5) Et vérifier le résultat reçu, pas le clic ; ou demander une API. (0,5)

**14.** Trois parmi, 0,5 chacune : seize développeurs seulement, très expérimentés, sur des projets qu'ils connaissent ; des outils du début 2025 ; les auteurs refusent de généraliser ; ils ont publié en 2026 un essai qui penche vers un gain, avec une mesure qu'ils jugent peu fiable.

# Exercice de code

**15.** Une solution, exécutée :

```python
def juger(avant, apres, test, passe):
    if not test.strip():
        return "aucun test"
    verdicts = {(True, False): "prouvée", (False, True): "corrigée",
                (False, False): "existait déjà", (True, True): "rien montré"}
    return verdicts[bool(passe(avant, test)), bool(passe(apres, test))]
```

| Critère | Points |
|------|--|
| Les quatre cas, dans le bon sens | 2 |
| Deux appels au plus | 1 |
| Test vide, sans appel | 1 |

# Diagnostic

**16.** Le correctif traite un **exemple**, pas la cause, et même pas celui du client : `voulu` vaut « zoé », donc le cas particulier ne sert pas. (1) Un test révélateur : `assert chercher(["Zoé"], "zoé") == ["Zoé"]`, ou mieux avec un autre nom, `chercher(["Ana"], "ana")`. (1) La correction compare les deux côtés sans la casse : `n.casefold() == voulu.casefold()`. (1) Question à poser aussi : comment les tests pouvaient-ils passer ? Aucun ne contenait le cas du client.

# Conception

**17.** Exemple de réponse complète :

| Élément | Exemple | Points |
|---|------|--|
| Confiés | écrire des tests à partir d'une règle donnée, puis relus ; renommer, nettoyer, avec des tests existants | 0,5 |
| Refusé | la formule de calcul d'une cotisation, ou les droits d'accès aux salaires | 0,5 |
| Contrôles | nos tests remis avant de juger ; tests cachés tirés de vraies fiches anonymisées ; nombre de tests surveillé ; bac à sable sans réseau ; deux relectures pour la paie | 1,5 |
| Arrêt | un défaut de paie livré, ou une relecture tombée sous une minute | 0,5 |

Accepter tout choix cohérent. Retirer un point si les contrôles reposent sur le bilan de l'agent, ou si des données réelles de salariés partent chez un fournisseur.
