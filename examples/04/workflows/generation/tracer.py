"""De la question à la réponse, nœud par nœud, avec un vrai modèle et sans appeler generate()."""
import pathlib
import sys
import time

sys.path[:0] = [str(pathlib.Path(__file__).parents[2] / "modele-reel"), str(pathlib.Path(__file__).parents[2] / "exemples-cours")]
import importlib  # noqa: E402

import torch  # noqa: E402
from commun import charger  # noqa: E402

distribution = importlib.import_module("05_echantillonnage").distribution


def choisir(scores, temperature, top_p, hasard):
    """Réduit aux 50 meilleurs scores, déforme la distribution, puis tire au sort."""
    origine = scores.softmax(-1)                           # Ce que pense le modèle, avant toute déformation.
    valeurs, rangs = scores.topk(50)
    probabilites = distribution(valeurs.tolist(), temperature, 0, top_p)
    tirage, total = hasard(), 0.0
    for rang, p in zip(rangs.tolist(), probabilites):
        total += p
        if tirage < total:
            return rang, origine[rang].item()
    return rangs[0].item(), origine[rangs[0]].item()


@torch.inference_mode()
def generer(question, nouveaux=20, temperature=0.0, top_p=1.0, graine=0, trace=print):
    tokeniseur, modele = charger()
    alea = torch.Generator().manual_seed(graine)
    ids = tokeniseur(question, return_tensors="pt").input_ids                    # 1. Tokeniser.
    trace(f"1. tokeniser    {ids.shape[1]} jetons")
    vecteurs = modele.get_input_embeddings()(ids)                                # 2. Vectoriser.
    trace(f"2. vectoriser   un tableau de {vecteurs.shape[1]} × {vecteurs.shape[2]}")
    debut = time.perf_counter()
    sortie = modele(inputs_embeds=vecteurs, use_cache=True)                      # 3. Traverser les couches.
    premier = time.perf_counter() - debut
    trace(f"3. traverser    {modele.config.num_hidden_layers} couches, cache de {sortie.cache.get_seq_length()} positions")
    trace(f"4. noter        {sortie.logits.shape[-1]} scores, un par jeton du vocabulaire")
    produits, durees = [], []
    for _ in range(nouveaux):
        jeton, p = choisir(sortie.logits[0, -1], temperature, top_p, lambda: torch.rand(1, generator=alea).item())   # 5.
        if jeton == tokeniseur.eos_token_id:                                     # 6. Arrêter.
            break
        produits.append(jeton)
        if len(produits) <= 3:
            trace(f"5. choisir      {tokeniseur.decode([jeton])!r}, probabilité {p:.1%}")
        debut = time.perf_counter()
        sortie = modele(torch.tensor([[jeton]]), cache=sortie.cache, use_cache=True)
        durees.append(time.perf_counter() - debut)
    trace(f"6. arrêter      après {len(produits)} jetons")
    texte = tokeniseur.decode(produits)                                          # 7. Décoder.
    trace(f"7. décoder      {texte!r}")
    trace(f"   premier jeton : {premier * 1000:.0f} ms, suivants : {sum(durees) / len(durees) * 1000:.0f} ms chacun")
    return texte


if __name__ == "__main__":
    generer(" ".join(sys.argv[1:]) or "A web server is a program that")
