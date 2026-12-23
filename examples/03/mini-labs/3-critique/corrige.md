# Corrigé : lecture critique de trois schémas

Observations faites sur les dessins, le 23 décembre 2026. Le texte qui les accompagne apporte parfois ce qui manque au dessin : un schéma circule souvent sans son texte.

| Question | A. AWS | B. NVIDIA | C. Databricks |
|---|---|---|---|
| Évaluation avant production ? | absente du dessin | absente du dessin | **oui**, « Evaluate Results » |
| Un échec ramène à une étape ? | non, l'anneau tourne dans un seul sens | une flèche revient vers la personnalisation | **oui**, vers le prompt ou l'évaluation |
| Fine-tuning facultatif ? | non : « Model Customization » est un passage obligé | non : la personnalisation est entre le modèle et l'entreprise | **oui**, réservé à une équipe et à des données étiquetées |
| Production dégradée ? | « Continuous Improvement », sans précision | non traité | retour à l'évaluation, mais pas de retour arrière |
| Critère de passage ? | aucun | aucun | « Room for improvement? », sans seuil |

## Une qualité par schéma

- **A** : le cadrage du besoin (« Scoping ») vient en premier, et l'amélioration ramène au cadrage.
- **B** : la recherche d'information est séparée du modèle. On voit que la connaissance peut rester en dehors.
- **C** : un arbre de décision, et trois façons prudentes de mettre en production.

## Ce que ferait une équipe trop obéissante

- Avec **A**, elle personnaliserait un modèle avant d'avoir essayé un simple prompt.
- Avec **B**, elle mettrait en production sans jamais avoir mesuré la qualité.
- Avec **C**, elle tournerait sans fin : il reste *toujours* une marge d'amélioration. Il faut écrire un seuil, par exemple « 90 % de réponses correctes sur nos 200 questions ».

## Une version corrigée

`Cadrer → Choisir → Prompt → Évaluer → [seuil atteint ?] → Canari → [mesures saines ?] → Production → Surveiller`

- Seuil non atteint : retour au levier le moins coûteux, d'abord le prompt, puis le RAG, puis le fine-tuning.
- Mesures dégradées : retour à la version précédente, *puis* analyse.
