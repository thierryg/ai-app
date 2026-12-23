# Objectif de la démonstration

Montrer qu'un fournisseur peut tomber sans que le client le voie, puis lire la dépense de chaque équipe.

# Préparation

- Docker démarré, images déjà téléchargées (1,75 Go pour LiteLLM).
- Trois terminaux : gateway, client, journal.
- Répétez la panne une fois avant la séance.

```bash
cd examples/09/workflows/litellm
cp .env.example .env            # puis remplacez les valeurs
docker compose up -d --build --wait
```

# Déroulé

**Partie 1, 30 minutes : un fournisseur tombe, le service continue.**

| Durée | Commande ou geste | Résultat attendu | À expliquer |
|----|----------|--------|----------|
| 5 min | montrer `config.yaml` | deux alias, un repli | l'application ne voit que `standard` |
| 5 min | `essai.py`, étapes 1 à 3 | 200, 401, 403, puis coût nul | clé virtuelle, cache exact |
| 10 min | étape 4, chronomètre visible | environ 8 s, 3 s, puis moins de 0,1 s | nouvel essai, repli, mise au repos |
| 10 min | la ligne de l'équipe ventes | 429 malgré le repli configuré | demander la cause avant de la donner |

**Partie 2, 30 minutes : le tableau des coûts par équipe.**

| Durée | Commande ou geste | Résultat attendu | À expliquer |
|----|----------|--------|----------|
| 8 min | calculer un coût à la main, au tableau | égal à la valeur affichée | microdollar par jeton |
| 7 min | étapes 5 et 6 | 0,000664 $ sur 0,0005 $ | contrôle après coup |
| 8 min | ouvrir `/ui/`, page *Teams* | barre rouge pour ventes | qui voit ces chiffres ? |
| 7 min | `exemples-cours/02_reserver.py` | 100 dépensés, puis 30 | réserver avant de payer |

Pour ouvrir l'interface : adresse `http://127.0.0.1:4000/ui/`, utilisateur `admin`, mot de passe égal à `LITELLM_MASTER_KEY`. Ne projetez pas le fichier `.env`.

Terminez par `docker compose down`. L'option `-v` efface aussi les comptes.

# Solution de repli

Sans Docker, la gateway de l'atelier suffit. Ses tests simulent pannes, délais et budgets. `exemples-cours/03_repli.py` montre l'effet de la mise au repos, et la capture du cours remplace le tableau de bord.
