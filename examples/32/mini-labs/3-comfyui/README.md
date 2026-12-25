# Mini-lab 3 : construire un workflow d'image dans ComfyUI (30 minutes)

**Sans ComfyUI, 15 minutes.** `depart.json` est un workflow que quelqu'un a rebranché trop vite. Trois fils sont au mauvais endroit.

```bash
cd examples/32/workflows/diffusion
python3 fabriquer.py --graphe ../../mini-labs/3-comfyui/depart.json --expliquer
```

1. Dessinez d'abord les sept nœuds sur papier, avec leurs fils.
2. Corrigez un reproche à la fois. Que transporte chaque fil : un modèle, du texte en nombres, une petite image, une vraie ?
3. Relisez l'explication à voix haute à votre voisin.

**Avec ComfyUI, 15 minutes** (2,1 Go à télécharger, plusieurs minutes par image sur un processeur) :

```bash
./comfyui.sh preparer && ./comfyui.sh servir
python3 fabriquer.py --sortie a.png
python3 fabriquer.py --regler 5.seed=7 --sortie b.png
python3 fabriquer.py --regler 5.steps=4 --sortie c.png
```

Avant chaque commande, prédisez ce qui va changer. Puis ouvrez <http://127.0.0.1:8188> et refaites le même graphe à la souris.

Point de contrôle : vous savez dire quel nœud changer pour une image deux fois plus large, et lequel pour un autre style.
