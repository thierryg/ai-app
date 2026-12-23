"""Le modèle répète la même phrase sans fin. À vous de le décrire, puis de le soigner."""
import argparse
import pathlib
import sys
from collections import Counter

sys.path.insert(0, str(pathlib.Path(__file__).parents[1] / "modele-reel"))
import torch  # noqa: E402
from commun import charger  # noqa: E402

DEBUT = "The server is down. The first thing to do is"


def boucle(jetons, taille=8):
    """Part des groupes de huit jetons déjà vus : 0 pour un texte varié, proche de 1 pour une boucle."""
    groupes = Counter(tuple(jetons[i:i + taille]) for i in range(len(jetons) - taille + 1))
    return 1 - len(groupes) / max(1, sum(groupes.values()))


@torch.inference_mode()
def generer(tokeniseur, modele, temperature, top_p, penalite, graine=0, longueur=120):
    entree = tokeniseur(DEBUT, return_tensors="pt")
    torch.manual_seed(graine)
    tirage = {"do_sample": True, "temperature": temperature, "top_p": top_p, "top_k": 0} if temperature else {"do_sample": False}
    sortie = modele.generate(**entree, max_new_tokens=longueur, repetition_penalty=penalite, pad_token_id=0, **tirage)
    return sortie[0, entree.input_ids.shape[1]:].tolist()


if __name__ == "__main__":
    analyseur = argparse.ArgumentParser(description=__doc__)
    analyseur.add_argument("--temperature", type=float, default=0)
    analyseur.add_argument("--top-p", type=float, default=1)
    analyseur.add_argument("--penalite", type=float, default=1)
    analyseur.add_argument("--graine", type=int, default=0)
    o = analyseur.parse_args()
    tokeniseur, modele = charger()
    jetons = generer(tokeniseur, modele, o.temperature, o.top_p, o.penalite, o.graine)
    print(DEBUT + tokeniseur.decode(jetons))
    print(f"\npart de répétition : {boucle(jetons):.0%}")
