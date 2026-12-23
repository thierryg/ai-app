# Suivi du projet

## État

| Phase | Contenu | État |
|---|---|---|
| 0 | Socle : syllabus, inventaire, gabarits, chaîne PDF, faux serveur LLM | Validée le 23 décembre 2026 |
| 1 | Chapitre 01, pilote | En cours |
| 2 à 32 | Chapitres 02 à 32 | En attente |
| 33 | Projet et assemblage | En attente |

## Décisions de la phase 0

- **Flowise remplacé par Activepieces** dans l'atelier du chapitre 19 : dépôt archivé le 13 août 2026. Flowise est présenté pour l'historique, signalé déprécié, et devient l'étude de cas du chapitre.
- **Modèle des TP : `qwen3.5:2b`** (Apache 2.0). Meilleur compromis mesuré sur le GPU de référence. Repli sur `granite4:micro`.
- **Troisième framework du chapitre 14 : CrewAI.** **Forge et CI locales : Forgejo.** **Secrets : OpenBao** comparé à Vault, dont la licence n'est plus libre.
- **Deux images Docker** : une pour les documents, une pour les sept langages. Les fichiers y sont copiés, sans montage, à cause de SSHFS.
- **Titres et durées** : `programme.yaml` fait foi, `make check` le compare à `PROMPT.md`.
- **Auteur des PDF** : Thierry GAYET, avec courriel, confirmé par le commanditaire.
- **Enchaînement** : tous les chapitres à la suite, sans validation intermédiaire, avec un niveau de détail d'ouvrage de référence.

## Mesure des modèles

RTX A500 (4 Gio), Ollama 0.40.25, contexte de 4 096 jetons, 23 décembre 2026.
Script et données : `outils/mesure-modeles/`.

| Modèle | TTFT | Jetons/s | Part GPU | Outils | Outil non abusif | JSON | Ancrage | Refus hors contexte |
|---|---|---|---|---|---|---|---|---|
| qwen3.5:0.8b | 64 ms | 72,4 | 100 % | 1/3 | oui | 0/3 | oui | oui |
| qwen3.5:2b | 101 ms | 38,3 | 94 % | 3/3 | oui | 3/3 | oui | oui |
| qwen3:1.7b | 116 ms | 33,7 | 100 % | 3/3 | oui | 1/3 | oui | oui |
| qwen3:4b | 212 ms | 25,4 | 86 % | 1/3 | oui | 0/3 | oui | oui |
| llama3.2:3b | 48 ms | 41,7 | 100 % | 3/3 | non | 3/3 | oui | non |
| granite4:micro | 50 ms | 36,6 | 100 % | 3/3 | oui | 2/3 | oui | oui |
| ministral-3:3b | 303 ms | 22,2 | 80 % | 3/3 | oui | 3/3 | oui | oui |

Limites : 3 essais par tâche, température nulle. Ces mesures servent à choisir un modèle de TP, pas à classer les modèles. Une première mesure de `qwen3.5:2b` était faussée par la mémoire du modèle précédent, pas encore libérée ; le script attend désormais cette libération, et `qwen3.5:2b` et `ministral-3:3b` ont été remesurés.

## Vérifications de la phase 0

- `make -j4 check` réussit dans le dépôt et depuis une copie neuve.
- Sept défauts injectés, tous détectés : pied de page de slide incomplet, durée fausse, renvoi et citation inconnus, crédit d'image absent, secret, chapitre incomplet, solution C++ erronée.
- PDF de démonstration relus en image. Les sept chaînes de langage répondent dans l'image ; seuls Python 3 et C++23 ont une solution testée, les cinq autres viennent avec le chapitre 01.
- Ollama de mesure : conteneur `cursus-ia-ollama`, arrêté, avec les deux modèles retenus. `docker start cursus-ia-ollama`, puis port local 11500.

## Points ouverts

- **Inventaire** : 392 technologies relevées. Existence, archivage, licence et activité proviennent de GitHub. Architecture et cas d'usage sont remplis pour les 50 technologies pratiquées ; les autres seront complétés au chapitre concerné. Les services commerciaux gardent la mention « à vérifier » pour la licence, ainsi que Camunda.
- **Liens non vérifiables automatiquement** (HTTP 403) : documentation de MySQL et d'OpenShift.
- **Études de cas** : les thèmes sont fixés, les sources publiques restent à trouver à la rédaction.
- **vLLM, SGLang, fine-tuning et vidéo** : non essayés sur ce GPU.
- **Images Docker** : versions des langages figées, mais les paquets Debian et l'étiquette `node:lts` peuvent évoluer à la reconstruction.
