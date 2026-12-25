"""LoRA, avec des matrices que l'on peut écrire au tableau, puis sur le vrai modèle.

    python3 scripts/conteneur.py adaptation python3 examples/27/exemples-cours/02_lora.py
"""
import os

import torch
from transformers import AutoConfig


def parametres(entree, sortie, rang):
    return entree * rang + rang * sortie


def main():
    # W : trois entrées, quatre sorties. Elle est gelée. On apprend A (1 ligne) et B (1 colonne).
    W = torch.tensor([[1., 0., 2.], [0., 1., 0.], [3., 0., 1.], [0., 2., 0.]])
    A, B = torch.tensor([[1., 0., -1.]]), torch.tensor([[2.], [0.], [1.], [0.]])
    x = torch.tensor([1., 2., 3.])
    print("B @ A =", (B @ A).tolist())
    print("Wx         =", (W @ x).tolist())
    print("Wx + B(Ax) =", (W @ x + B @ (A @ x)).tolist())
    print("(W + BA)x  =", ((W + B @ A) @ x).tolist(), " fusionné : même résultat, une seule matrice")
    print(f"rang de BA : {torch.linalg.matrix_rank(B @ A)} ; appris : {A.numel() + B.numel()} nombres au lieu de {W.numel()}")
    print(f"au départ, B = 0 : l'écart vaut {float((torch.zeros_like(B) @ A).abs().max())}, le modèle n'a pas changé\n")

    c = AutoConfig.from_pretrained(os.environ["MODELE"])
    d, tete = c.hidden_size, c.hidden_size // c.num_attention_heads
    couche = {"q_proj": (d, d), "k_proj": (d, tete * c.num_key_value_heads), "v_proj": (d, tete * c.num_key_value_heads), "o_proj": (d, d),
              "gate_proj": (d, c.intermediate_size), "up_proj": (d, c.intermediate_size), "down_proj": (c.intermediate_size, d)}
    plein = sum(e * s for e, s in couche.values()) * c.num_hidden_layers
    for nom, (e, s) in couche.items():
        print(f"  {nom:9} {e:4} × {s:4} = {e * s:7} nombres, LoRA de rang 8 : {parametres(e, s, 8):5}")
    for rang in (1, 8, 32):
        n = sum(parametres(e, s, rang) for e, s in couche.values()) * c.num_hidden_layers
        print(f"rang {rang:2} sur {c.num_hidden_layers} couches : {n:9} nombres appris, {n / plein:.1%} de {plein}")


if __name__ == "__main__":
    main()
