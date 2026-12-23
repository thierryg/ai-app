"""Suivre une phrase dans un vrai modèle : jetons, attention, puis prédiction."""
import sys

import torch
from commun import charger

TEXTE = sys.argv[1] if len(sys.argv) > 1 else "The capital of France is"


@torch.inference_mode()
def principal():
    tokeniseur, modele = charger("eager")          # « eager » : la seule version qui rend les poids d'attention.
    entree = tokeniseur(TEXTE, return_tensors="pt")
    jetons = [tokeniseur.decode(i) for i in entree.input_ids[0]]
    print("jetons  :", list(zip(jetons, entree.input_ids[0].tolist())))

    sortie = modele(**entree, output_attentions=True, output_hidden_states=True)
    print("vecteurs:", tuple(sortie.hidden_states[0].shape), "à l'entrée,", len(sortie.attentions), "couches,",
          sortie.attentions[0].shape[1], "têtes")

    print("\nattention du dernier jeton, moyenne des têtes")
    for couche in (0, 14, 29):
        poids = sortie.attentions[couche][0, :, -1].mean(0)
        print(f"  couche {couche + 1:>2} : " + "  ".join(f"{j.strip()}={p:.2f}" for j, p in zip(jetons, poids)))

    probabilites = sortie.logits[0, -1].softmax(-1)
    print("\nsuite la plus probable")
    for p, i in zip(*probabilites.topk(5)):
        print(f"  {tokeniseur.decode(i)!r:<14}{p:.1%}")
    print("nombre de paramètres :", f"{sum(p.numel() for p in modele.parameters()):,}".replace(",", " "))


if __name__ == "__main__":
    principal()
