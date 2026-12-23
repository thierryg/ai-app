"""Le même début, trois températures, trois tirages : ce que l'on gagne et ce que l'on perd."""
import torch
from commun import charger

DEBUT = "To restart the web server, you should"


@torch.inference_mode()
def principal():
    tokeniseur, modele = charger()
    entree = tokeniseur(DEBUT, return_tensors="pt")
    for temperature in (0.2, 0.8, 1.8):
        print(f"température {temperature}")
        for graine in range(3):
            torch.manual_seed(graine)
            sortie = modele.generate(**entree, max_new_tokens=14, do_sample=True, temperature=temperature,
                                     top_k=0, pad_token_id=0)
            print("   …" + tokeniseur.decode(sortie[0, entree.input_ids.shape[1]:]).replace("\n", "⏎"))


if __name__ == "__main__":
    principal()
