"""Mesurer l'effet du cache."""
import torch


def sans_cache(modele, prompt, nouveaux):
    suite = prompt
    for _ in range(nouveaux):
        scores = modele(suite, use_cache=False).logits[:, -1]
        suite = torch.cat([suite, scores.argmax(-1, keepdim=True)], dim=1)
    return suite


def avec_cache(modele, prompt, nouveaux):
    suite, entree, cache = prompt, prompt, None
    for _ in range(nouveaux):
        sortie = modele(entree, cache=cache, use_cache=True)
        cache = sortie.cache
        entree = sortie.logits[:, -1].argmax(-1, keepdim=True)
        suite = torch.cat([suite, entree], dim=1)
    return suite
