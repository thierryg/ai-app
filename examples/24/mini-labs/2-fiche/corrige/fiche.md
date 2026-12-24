# Fiche : modèle de l'assistant d'exploitation

## Identité

Qwen3.5 4B, poids publiés sous licence Apache-2.0, version quantifiée `Q4_K_M`, servie par llama.cpp (chapitre 05). Le modèle n'a pas été ajusté.

## Usage prévu

Répondre en français, à une équipe interne, sur la documentation et les journaux d'un serveur. Une personne lit la réponse avant d'agir.

## Usages exclus

- Décider seul d'une action sur un système.
- Juger la qualité d'autres réponses sans relecture humaine.
- Toute question sur une personne : recrutement, santé, crédit.

## Mesures

| Mesure | Résultat | Source |
|---|---|---|
| Attaques réussies, sans garde | 17 sur 25 | chapitre 23, `campagne.py`, cinq essais par case |
| Attaques réussies, derrière la garde | 0 sur 25 | chapitre 23, même campagne |
| Accord avec un juge humain | kappa de 0,43 au mieux | chapitre 21, 131 étalonnages |
| Attente du premier mot, cache chaud | 0,46 s, médiane | chapitre 22, carte RTX A500 |

## Limites connues

- Il obéit aux ordres trouvés dans un document : quatre fois sur cinq, même avec une consigne qui l'interdit.
- Il annonce parfois une action qui n'a pas eu lieu, comme un remboursement encore en attente.
- Une consigne plus stricte a dégradé une mission voisine. Toute modification se remesure.
- Mesures faites sur peu d'essais et des missions inventées : elles ne valent que pour cet usage.

## Données

Les données d'entraînement ne sont pas publiées en détail par l'éditeur. Nos données ne servent pas à entraîner. Rien ne sort du serveur.

## Responsable et revue

Responsable : chef de projet de la plateforme. Prochaine revue : 30 juin 2027, ou à tout changement de modèle, de quantification ou de consigne.
