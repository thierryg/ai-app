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

| Question | Réponse | Pourquoi les autres sont fausses |
|--|--|--------------|
| 1 | B | une métrique dit qu'il y a un problème ; un journal raconte un instant ; un tableau de bord affiche des métriques |
| 2 | C | l'en-tête ne transporte ni contenu, ni nom, ni durée |
| 3 | A | la norme demande d'ignorer ; refuser ferait dépendre le service de sa télémétrie |
| 4 | D | rien n'est en erreur : l'histoire est coupée, et personne ne le signale |
| 5 | B | le span de l'agent contient déjà la somme de ses appels |
| 6 | C | les trois autres ont peu de valeurs ; une conversation de plus crée une série de plus |
| 7 | D | A et C font payer l'utilisateur ; B remplit la mémoire |
| 8 | A | à taux égal on garde **plus** ; et la part d'erreurs y est gonflée : ne la calculez jamais sur les traces |
| 9 | C | l'écriture n'a pas changé (A), et ni B ni D ne jouent sur l'attente d'un appel |
| 10 | B | A n'est pas un symptôme ; C arrive chaque nuit ; D n'appelle aucune action |

# Questions ouvertes

**11.** Métrique : est-ce que cela va mal, et depuis quand ? Trace : où passe le temps, dans cette demande ? Journal : que s'est-il passé à cet instant ? (1) Le **numéro de trace**, écrit dans chaque journal. (0,5)

**12.** Une petite part très lente disparaît dans la moyenne, et la moyenne peut être un temps que personne n'a attendu. (0,5) Médiane et 95e centile. (0,5) L'histogramme ne garde que des cases : le centile est estimé, avec une erreur qui peut atteindre la largeur de la case. (0,5)

**13.** Les noms peuvent changer d'une version à l'autre : un tableau de bord ou une alerte peut devenir muet, sans erreur. (0,5) Deux précautions parmi : noter la version suivie ; écrire les noms à un seul endroit ; tester les alertes ; alerter sur l'**absence** de mesure ; traduire les noms dans le collecteur pendant la transition. (1)

**14.** Pour : sans le contenu, on ne peut pas expliquer une mauvaise réponse. Contre : il contient des données personnelles, lues par toute l'équipe, gardées longtemps. (1) En production : rien par défaut ; au besoin, un stockage séparé, avec ses propres droits et une durée courte, et une simple référence dans la trace. (0,5)

# Exercice de code

```python
def bilan(spans):
    """Rend {trace: {"cout", "duree", "attente", "erreur"}}."""
    resultats = {}
    for s in spans:
        r = resultats.setdefault(s["trace"], {"cout": 0.0, "duree": None, "attente": 0.0, "erreur": None})
        a = s["attributs"]
        if s["nom"].startswith("chat"):
            r["cout"] += a.get("cursus.cout", 0)
            r["attente"] += a.get("gen_ai.response.time_to_first_chunk", 0)
        if s["parent"] is None:
            r["duree"] = s["fin"] - s["debut"]
        elif "error.type" in a:
            premier = r.get("_debut")
            if premier is None or s["debut"] < premier:
                r["_debut"], r["erreur"] = s["debut"], f'{s["nom"]} : {a["error.type"]}'
    for r in resultats.values():
        r.pop("_debut", None)
        r["cout"] = round(r["cout"], 6)
    return resultats
```

- Coût pris sur les appels `chat`, et eux seuls : 1,5 point. Additionner tous les spans : 0.
- Racine absente : `None`, sans exception : 0,5 point.
- Attente, avec un attribut parfois absent : 0,5 point.
- Première erreur **dans le temps**, et non dans l'ordre d'arrivée : 1 point.
- La racine en échec n'est pas une étape : 0,5 point.

# Diagnostic

1. (1 point) Ni plus de trafic (410 puis 395 missions), ni un modèle ralenti (premier mot stable), ni un cache perdu (93 %), ni un outil en panne (1 %). Deux, avec leur mesure, suffisent.
2. (1 point) Il **tourne en rond** : il cherche, reçoit une liste vide, et recommence. Chaque appel relit une conversation plus longue, d'où plus de jetons. Rien n'est en erreur : une liste vide est une réponse valable.
3. (1 point) Dans l'heure : arrêter après trois appels identiques, ou baisser la limite de tours. L'outil doit dire « aucun client trouvé, ne recommencez pas ». Chercher ce qui a changé à 14 heures dans la recherche de clients. Mesure à ajouter : les tours par mission, au 95e centile, ou le nombre d'appels identiques de suite.

# Conception

Un point par bloc.

- **Signaux et contenu** (1). Métriques gardées un an, traces sans contenu 30 jours. Le contenu est un dossier médical : il reste dans le stockage de l'hôpital, chiffré, avec droits et journal d'accès, quelques jours ; la trace n'en garde que la référence. Chaque résumé affiche son numéro de trace, pour le signalement du lendemain.
- **Volume et étiquettes** (1). 6 000 traces par jour : c'est peu, on peut **toutes** les garder. Étiquettes : service (40), modèle, version de la consigne, type d'erreur. Jamais le patient, le soignant ou le dossier.
- **Trois alertes** (1), par exemple : plus de 5 % de résumés en échec pendant dix minutes, passer au fournisseur de secours ou au mode manuel ; premier mot ou durée au 95e centile au-dessus de la limite promise, réduire la charge ; aucun résumé reçu depuis quinze minutes en journée, vérifier l'application et le collecteur. Une alerte sans action ne rapporte rien.
