"""Mesurer l'effet du cache. Complétez « avec_cache »."""
import torch


def sans_cache(modele, prompt, nouveaux):
    suite = prompt
    for _ in range(nouveaux):
        scores = modele(suite, use_cache=False).logits[:, -1]
        suite = torch.cat([suite, scores.argmax(-1, keepdim=True)], dim=1)
    return suite


def avec_cache(modele, prompt, nouveaux):
    # À FAIRE. Le premier appel lit tout le prompt. Les suivants ne donnent que le dernier jeton,
    # avec le cache rendu par l'appel précédent : sortie.cache.
    raise NotImplementedError
