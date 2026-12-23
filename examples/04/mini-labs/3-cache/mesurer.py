"""Compare les deux fonctions : même texte, durées différentes. MODULE choisit depart ou corrige."""
import importlib
import os
import pathlib
import sys
import time

sys.path[:0] = [str(pathlib.Path(__file__).parent), str(pathlib.Path(__file__).parents[2] / "modele-reel")]
import torch  # noqa: E402
from commun import charger  # noqa: E402

TEXTE = "A server receives requests, processes them and sends back an answer. "


@torch.inference_mode()
def mesurer(module, longueurs=(64, 256), nouveaux=24):
    tokeniseur, modele = charger()
    resultats = []
    for longueur in longueurs:
        prompt = tokeniseur(TEXTE * 40, return_tensors="pt").input_ids[:, :longueur]
        modele(prompt)                                     # Tour de chauffe, non mesuré.
        ligne = [longueur]
        textes = []
        for fonction in (module.sans_cache, module.avec_cache):
            debut = time.perf_counter()
            textes.append(fonction(modele, prompt, nouveaux))
            ligne.append(time.perf_counter() - debut)
        resultats.append((*ligne, torch.equal(*textes)))
    return resultats


if __name__ == "__main__":
    print("prompt   sans cache   avec cache   rapport   même texte")
    for longueur, sans, avec, egal in mesurer(importlib.import_module(os.environ.get("MODULE", "corrige"))):
        print(f"{longueur:>6}{sans:>11.2f} s{avec:>11.2f} s{sans / avec:>10.1f}{'oui' if egal else 'NON':>13}")
