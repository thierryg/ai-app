# Objectif de la démonstration

Montrer en deux heures la vie d'un modèle : refait à l'identique, promu avec un nom, puis trompé par le monde. Trois démonstrations, dans le même espace.

# Préparation

- La veille : construire l'image `mlops`, puis lancer `atelier.sh demarrer` une fois.
- Deux terminaux dans l'espace (`atelier.sh ouvrir`), et un navigateur sur MLflow (`atelier.sh interface`).
- Sur le tableau, avant de commencer : « une saturation manquée = 240 min, une fausse alerte = 15 min ». Laissez la salle contester ces nombres.

# Déroulé

| Durée | Commande ou geste | Résultat attendu | À expliquer |
|----|----------|--------|----------|
| 45 min | **Une expérience retrouvée et rejouée** | | |
| 10 min | `dvc repro`, puis encore `dvc repro` | 26 s, puis rien | on compare des contenus, pas des dates |
| 10 min | changer un commentaire, puis un réglage | la chaîne repart de l'étape touchée | où est écrite l'empreinte ? `dvc.lock` |
| 15 min | cloner ailleurs, `dvc repro`, comparer la version | `39b76ee18f`, deux fois | refaire le modèle, refaire le fichier |
| 10 min | les essais dans MLflow | quatre essais, triés par coût | un F1 plus bas, un coût deux fois moindre |
| 45 min | **Promotion entre trois environnements** | | |
| 10 min | `enregistrer` avec un fichier hors de Git | refus | pourquoi ce refus fait gagner du temps |
| 15 min | `promouvoir prod` trop tôt, puis sans nom | deux refus | qui décide de quoi |
| 10 min | la bonne suite, puis `etat` | une ligne par version | de l'alias aux données exactes |
| 10 min | une demande au service | une réponse, un bilan | le même calcul des deux côtés |
| 30 min | **Une dérive sur le tableau de bord** | | |
| 5 min | montrer la figure des deux mondes, **sans les légendes** | la salle devine | dérive des données, dérive du concept |
| 15 min | `surveiller.py`, quatre mondes | quatre décisions | lire « journaux 0.01 », pas « 0.67 » |
| 5 min | réentraîner au jour 312, puis 335 | refus, puis candidat | voir n'est pas pouvoir réparer |
| 5 min | `retour --par bob` | l'ancien modèle sert | essayer le retour un jour calme |

# Commandes

```bash
dvc repro && git add . && git commit -m "Premier modèle"
git clone . /tmp/ailleurs && (cd /tmp/ailleurs && dvc repro -q; grep -o '"version": "[^"]*"' sorties/mesures.json)
python3 registre.py enregistrer
python3 registre.py promouvoir preprod
python3 registre.py promouvoir prod --par alice
head -3 demandes.jsonl | MODELE=service/prod/modele.json python3 prevoir.py
for m in normal fraction vidange sans_purge; do python3 surveiller.py --jour 335 --monde $m; done
python3 reentrainer.py && python3 registre.py promouvoir prod --par alice
python3 registre.py retour --par bob
```

# Solution de repli

L'image est lourde : si elle manque, les exemples 01, 03, 04, 05 et 06 marchent avec Python seul, sauf `commun.py`, qui demande PyYAML. Les mini-labs et le service n'ont besoin de rien. Les sorties réelles de chaque étape sont dans le cours : faites-les **prédire** avant de les montrer.
