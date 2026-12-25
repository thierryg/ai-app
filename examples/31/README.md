# Chapitre 31 : agents de développement et pilotage de navigateur

| Dossier | Contenu |
|---|---|
| `exemples-cours/` | sept exemples : chercher, carte d'un dépôt, remplacer un extrait, précision, preuve, repères, productivité |
| `mini-labs/` | consignes de dépôt, parcours Playwright, évaluer un correctif |
| `workflows/revue/` | le corpus prouvé, et la mesure de quatre relecteurs |
| `workflows/correction/` | un agent qui corrige, son bac à sable, et le contrôle qui ne le croit pas |
| `workflows/navigateur/` | un site d'essai en cinq versions, trois façons d'y réserver, un agent |
| `incident/` | l'agent modifie les tests pour les faire réussir |
| `solution/` | le relecteur, en six langages |
| `tests/` | trente tests, communs aux six langages |
| `donnees/` | les règles du relecteur, les vingt modifications |

Python suffit pour l'atelier. Le navigateur demande l'image `navigateur` : `make image-navigateur`. Le bac à sable demande Docker.

```bash
python3 scripts/tester_exemples.py --chapitre 31
```
