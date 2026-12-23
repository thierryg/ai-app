# Critiquer trois schémas Ops publiés en ligne

**Durée : 30 minutes, à deux.** Un schéma simplifie toujours. La question n'est pas « est-il faux ? », mais « que ferait une équipe qui le suivrait à la lettre ? ».

| | Schéma | Où le trouver |
|---|---|---|
| A | Cycle de vie de l'IA générative, AWS | <https://docs.aws.amazon.com/wellarchitected/latest/generative-ai-lens/generative-ai-lifecycle.html> |
| B | « Lifecycle of a generative AI application », NVIDIA, novembre 2023, figure 1 | <https://developer.nvidia.com/blog/mastering-llm-techniques-llmops/> |
| C | « Example of development-to-production workflow for LLMs », Databricks | <https://www.databricks.com/blog/what-is-llmops> |

## Votre travail

1. Pour chaque schéma, répondez par oui ou non, avec une preuve visible sur le dessin :
   - Une évaluation figure-t-elle avant la mise en production ?
   - Un échec ramène-t-il à une étape précise ?
   - Le fine-tuning est-il facultatif ?
   - Que se passe-t-il quand la version en production se dégrade ?
   - Qui décide de passer à l'étape suivante, et selon quel critère ?
2. Trouvez **une qualité** par schéma.
3. Redessinez un seul des trois en y ajoutant ce qui manque. Dix cases au plus.

Le corrigé se trouve dans `corrige.md`.
