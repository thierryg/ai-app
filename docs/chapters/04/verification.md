Durée : 1 heure. QCM 15 minutes, questions ouvertes 15 minutes, code, diagnostic et conception 30 minutes. Total : 20 points. Calculatrice autorisée.

# QCM

Une seule bonne réponse par question, 1 point chacune.

**1.** Quelle famille convient le mieux pour classer des courriels en quatre catégories, à grand volume ? *(objectif : connaître)*

- A. un décodeur
- B. un encodeur
- C. un modèle de diffusion
- D. Word2Vec seul

**2.** Que garantit une température de 0 ? *(objectif : diagnostiquer)*

- A. une réponse exacte
- B. l'absence de répétition
- C. le choix du jeton le plus probable
- D. une réponse plus courte

**3.** On applique BPE à « ababab ». Quelle est la première fusion ? *(objectif : développer)*

- A. `b` + `a`
- B. `a` + `b`
- C. `ab` + `ab`
- D. aucune

**4.** Un modèle annonce 100 milliards de paramètres, dont 5 actifs, à 1 octet chacun. Quelle mémoire prévoir pour les poids ? *(objectif : concevoir)*

- A. 5 Go
- B. 20 Go
- C. 100 Go
- D. 500 Go

**5.** Sans information de position, que devient « le chien mord l'homme » face à « l'homme mord le chien » ? *(objectif : expliquer)*

- A. l'attention compare les mêmes paires et donne les mêmes scores
- B. le modèle refuse la phrase
- C. le masque suffit à tout distinguer
- D. les jetons changent

**6.** Pourquoi les clés et les valeurs du passé restent-elles valables ? *(objectif : expliquer)*

- A. la température est fixe
- B. un jeton ne dépend jamais de ceux qui le suivent
- C. elles sont arrondies
- D. le tokeniseur est déterministe

# Questions ouvertes

**7.** Placez ces dix modèles sur l'arbre d'évolution, en indiquant pour chacun sa famille ou l'idée qu'il apporte : Word2Vec, Transformer, BERT, T5, GPT-3, InstructGPT, LLaMA, Mixtral, DeepSeek-R1, Kimi K3. *(2 points, objectif : connaître)*

**8.** Une requête vaut (1 ; 0). Les clés sont (1 ; 0), (0 ; 1) et (1 ; 0). Calculez les trois poids d'attention, avec la division par √2, d'abord sans masque, puis pour le deuxième jeton avec masque causal. On donne e^0,707^ ≈ 2,028. *(2 points, objectif : expliquer)*

# Exercice de code

**9.** Écrivez `top_p(probabilites, p)`. La fonction garde le plus petit groupe de jetons, pris du plus probable au moins probable, dont le total atteint `p`, puis renvoie une liste de même taille dont la somme vaut 1. À égalité, le plus petit indice passe d'abord. *(4 points, objectif : développer)*

```text
top_p([0.1, 0.6, 0.3], 0.8)  →  [0, 0.667, 0.333]
```

# Diagnostic

**10.** Un assistant fonctionne bien en test. En production, 8 % des réponses s'arrêtent au milieu d'une phrase, et 3 % répètent un paragraphe jusqu'à la même longueur. Réglages : `temperature` 0, `max_tokens` 400. *(3 points, objectif : diagnostiquer)*

Expliquez les deux symptômes, donnez la mesure qui les distingue, puis une correction pour chacun.

# Conception

**11.** Voici deux candidats pour répondre à des techniciens, en français. A : 84 % à un test public de 200 questions, chiffre publié par l'éditeur, effort de raisonnement maximal. B : 81 % au même test, mesuré par un laboratoire indépendant, réglage par défaut. Que concluez-vous, et comment décidez-vous ? *(3 points, objectif : concevoir)*
