Ce document vérifie la chaîne documentaire. Il ne fait pas partie du programme.

# Texte, encadrés et formules

Un modèle de langage traite des *jetons* (tokens). La méthode d'attention [@vaswani2017attention] se résume à une formule :

$$\operatorname{Attention}(Q, K, V) = \operatorname{softmax}\left(\frac{QK^\top}{\sqrt{d_k}}\right)V$$

::: question
Pourquoi diviser par $\sqrt{d_k}$ ? Sans cela, les produits scalaires grandissent avec la dimension et la fonction softmax devient presque binaire.
:::

::: attention
Un encadré « Attention » donne le symptôme observable, pas seulement le conseil.
:::

::: {.minilab titre="appeler le faux modèle (15 min)"}
Lancez le faux serveur, puis envoyez-lui une question avec `curl`.
:::

::: panne
Arrêtez le serveur et relancez le programme. Quel code de retour obtenez-vous ?
:::

::: retenir
Un résultat se vérifie en exécutant le code, jamais de mémoire.
:::

# Code inclus depuis un fichier testé

```{include="examples/00/solution/python3/client.py" lignes="8-16"}
```

La même fonction en C++23 rend l'échec visible dans le type de retour.

```{include="examples/00/solution/cpp23/client.cpp" lignes="20-24"}
```

Exécution avec le faux serveur :

```{.bash}
$ LLM_BASE_URL=http://127.0.0.1:8099/v1 python3 client.py "Bonjour"
Écho : Bonjour
```

# Tableaux et figures

| Source | Format | Rendu |
|--------|--------|-------|
| PlantUML | `.puml` | séquences et structures UML |
| Mermaid | `.mmd` | processus et workflows |
| Graphviz | `.dot` | graphes |

: Trois formats de diagrammes {#tbl:formats}

Le [](#tbl:formats) liste les formats. La [](#fig:echange) montre un échange, la [](#fig:chaine) la chaîne de production et la [](#fig:ops) les couleurs des cinq cycles Ops.

![Une question, du programme au modèle](diagrams/echange.puml){#fig:echange width=75%}

![La chaîne de production documentaire](diagrams/chaine.mmd){#fig:chaine width=95%}

![Une couleur constante par cycle Ops](diagrams/ops.dot){#fig:ops width=95%}

![Une technicienne ou un technicien devant une baie de serveurs. Photo : Derrick Coetzee, CC0](images/baie-serveurs.jpg){#fig:baie width=60%}

# Glossaire

<!-- glossaire -->

# Références en ligne

- Documentation de Pandoc : <https://pandoc.org/MANUAL.html>, consultée le 23 décembre 2026.
