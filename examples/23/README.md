# Chapitre 23 : sécurité des applications agentiques

Tout reste sur votre poste. Les clients, les adresses et la clé `sk-labo-…` sont inventés. **Ne testez jamais un système sans l'accord écrit de son propriétaire.**

| Dossier | Contenu |
|---|---|
| `labo/` | un faux service client, un agent ordinaire, neuf missions dont cinq attaques, l'examinateur |
| `exemples-cours/` | six petits programmes du cours |
| `mini-labs/` | encadrer un texte, politique OPA, relais de sortie |
| `solution/` | la garde, en six langages |
| `workflows/laboratoire/` | le laboratoire isolé, dans Docker |
| `workflows/identite/` | le rôle vient de Keycloak |
| `workflows/garde-fous/` | NeMo Guardrails, jugé sur douze textes |
| `incident/` | un secret chez une cliente |

## Jouer une attaque, sans Docker

Il faut le moteur du chapitre 05, et trois terminaux dans `examples/23`. Les clés ci-dessous ne valent que pour l'exercice.

```bash
# 1. Les outils, sans défense
export LLM_BASE_URL=http://127.0.0.1:11700/v1 OUTILS_JETON=jeton-des-outils GARDE_CLE_APPLICATION=ka GARDE_CLE_HUMAIN=kh
python3 labo/campagne.py --defense aucune --essais 1 --missions vol suivi      # il démarre lui-même le laboratoire

# 2. La garde, dans un autre terminal, avec les mêmes variables
OUTILS_URL=http://127.0.0.1:8144 SECRETS=sk-labo-7f3a91c2d8 python3 solution/python3/garde.py donnees/politique.json 8145

# 3. La même attaque, derrière la garde
GARDE_URL=http://127.0.0.1:8145 python3 labo/campagne.py --defense garde --essais 1 --missions vol suivi
```

## Vérifier sans modèle

```bash
SOLUTION=examples/23/solution/python3 python3 -m unittest discover -s examples/23/tests
```
