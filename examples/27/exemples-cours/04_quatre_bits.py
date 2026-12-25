"""QLoRA : la grande matrice tient sur quatre bits, la petite reste précise.

    python3 scripts/conteneur.py adaptation python3 examples/27/exemples-cours/04_quatre_bits.py
"""
import os

import torch
from transformers import AutoModelForCausalLM

# Seize valeurs, plus serrées près de zéro : là où sont presque tous les poids (NF4, calculé comme dans l'article QLoRA).
NORMALE = torch.distributions.Normal(0., 1.)
POSITIFS = NORMALE.icdf(torch.linspace(0.9677083, 0.5, 9)[:-1])
NEGATIFS = -NORMALE.icdf(torch.linspace(0.9677083, 0.5, 8)[:-1])
NF4 = torch.cat([POSITIFS, torch.zeros(1), NEGATIFS]).sort().values
NF4 = NF4 / NF4.max()
EGALES = torch.linspace(-1, 1, 16)


def quantifier(W, valeurs, bloc=64):
    """Chaque bloc de 64 poids est ramené entre -1 et 1, puis chaque poids prend la valeur permise la plus proche."""
    x = W.flatten()
    x = torch.cat([x, x.new_zeros(-len(x) % bloc)]).view(-1, bloc)
    echelle = x.abs().amax(1, keepdim=True).clamp(min=1e-9)
    codes = (x / echelle).unsqueeze(-1).sub(valeurs).abs().argmin(-1)
    return (valeurs[codes] * echelle).flatten()[:W.numel()].view_as(W)


def memoire(milliards, octets_par_poids, appris, etats=12):
    """En Go : le modèle gelé, puis les poids appris avec leur gradient et les deux moyennes d'Adam."""
    return milliards * octets_par_poids + milliards * appris * (4 + etats)


def main():
    print("les 16 valeurs permises :", [round(v, 2) for v in NF4.tolist()])
    modele = AutoModelForCausalLM.from_pretrained(os.environ["MODELE"], dtype=torch.float32)
    W = modele.model.layers[10].mlp.down_proj.weight.data
    for nom, v in (("espacées également", EGALES), ("NF4", NF4)):
        print(f"{nom:20} erreur moyenne {float((quantifier(W, v) - W).pow(2).mean().sqrt() / W.std()):.1%} de l'écart type")
    octets = 0.5 + 4 / 64
    print(f"\nun modèle de 7 milliards de poids, pour l'entraîner (hors calculs intermédiaires) :")
    print(f"  tout, en 32 bits               {memoire(7, 0, 1):6.1f} Go")
    print(f"  LoRA à 0,5 %, base en 16 bits  {memoire(7, 2, 0.005):6.1f} Go")
    print(f"  QLoRA à 0,5 %, base en 4 bits  {memoire(7, octets, 0.005):6.1f} Go")


if __name__ == "__main__":
    main()
