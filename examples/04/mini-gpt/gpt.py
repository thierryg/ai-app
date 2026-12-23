"""Un GPT complet en moins de cent lignes : même architecture que les grands, dix mille fois plus petit."""
import argparse
import math
import pathlib
import sys
import time

import torch
from torch import nn
from torch.nn import functional as F

RACINE = pathlib.Path(__file__).parents[1]
sys.path.insert(0, str(RACINE / "solution/python3"))
import mini  # noqa: E402  Le tokeniseur BPE de l'atelier.

CONTEXTE, DIMENSION, TETES, COUCHES = 64, 128, 4, 3


class Attention(nn.Module):
    def __init__(self):
        super().__init__()
        self.qkv, self.sortie = nn.Linear(DIMENSION, 3 * DIMENSION), nn.Linear(DIMENSION, DIMENSION)
        self.register_buffer("masque", torch.tril(torch.ones(CONTEXTE, CONTEXTE, dtype=torch.bool)))

    def forward(self, x):
        lot, n, _ = x.shape
        q, k, v = (t.view(lot, n, TETES, -1).transpose(1, 2) for t in self.qkv(x).chunk(3, dim=-1))
        scores = q @ k.transpose(-2, -1) / math.sqrt(k.shape[-1])
        poids = scores.masked_fill(~self.masque[:n, :n], -math.inf).softmax(-1)
        return self.sortie((poids @ v).transpose(1, 2).reshape(lot, n, DIMENSION))


class Bloc(nn.Module):
    def __init__(self):
        super().__init__()
        self.norme1, self.norme2, self.attention = nn.LayerNorm(DIMENSION), nn.LayerNorm(DIMENSION), Attention()
        self.reflexion = nn.Sequential(nn.Linear(DIMENSION, 4 * DIMENSION), nn.GELU(), nn.Linear(4 * DIMENSION, DIMENSION))

    def forward(self, x):
        x = x + self.attention(self.norme1(x))      # Les jetons échangent des informations.
        return x + self.reflexion(self.norme2(x))   # Chaque jeton travaille seul.


class MiniGPT(nn.Module):
    def __init__(self, vocabulaire):
        super().__init__()
        self.jetons, self.positions = nn.Embedding(vocabulaire, DIMENSION), nn.Embedding(CONTEXTE, DIMENSION)
        self.blocs, self.norme = nn.Sequential(*(Bloc() for _ in range(COUCHES))), nn.LayerNorm(DIMENSION)
        self.tete = nn.Linear(DIMENSION, vocabulaire)

    def forward(self, ids):
        x = self.jetons(ids) + self.positions(torch.arange(ids.shape[1]))
        return self.tete(self.norme(self.blocs(x)))


def lot(donnees, taille=24):
    debuts = torch.randint(len(donnees) - CONTEXTE - 1, (taille,)).tolist()
    return (torch.stack([donnees[d:d + CONTEXTE] for d in debuts]),
            torch.stack([donnees[d + 1:d + CONTEXTE + 1] for d in debuts]))      # La réponse : la suite, décalée d'un jeton.


def perte(modele, x, y):
    return F.cross_entropy(modele(x).flatten(0, 1), y.flatten())


@torch.no_grad()
def ecrire(modele, fusions, debut, nouveaux=60, temperature=0.8):
    ids = mini.encoder(debut, fusions)
    for _ in range(nouveaux):
        scores = modele(torch.tensor([ids[-CONTEXTE:]]))[0, -1]
        ids.append(torch.multinomial((scores / temperature).softmax(-1), 1).item())
    return bytes(mini.decoder(ids, fusions)).decode("utf-8", "replace")


def entrainer(pas=600, fusions=256, trace=print):
    torch.manual_seed(1)
    texte = (RACINE / "donnees/fables.txt").read_text()
    regles = mini.entrainer(texte, fusions)
    donnees = torch.tensor(mini.encoder(texte, regles))
    coupe = int(0.9 * len(donnees))
    modele = MiniGPT(256 + len(regles))
    trace(f"{len(texte.encode())} octets, {len(donnees)} jetons, {sum(p.numel() for p in modele.parameters())} paramètres")
    trace(f"hasard pur : perte de {math.log(256 + len(regles)):.2f}")
    optimiseur, debut = torch.optim.AdamW(modele.parameters(), lr=1e-3), time.perf_counter()
    for etape in range(pas + 1):
        if etape % 200 == 0:
            with torch.no_grad():
                vue = sum(perte(modele, *lot(donnees[:coupe])).item() for _ in range(8)) / 8
                inedite = sum(perte(modele, *lot(donnees[coupe:])).item() for _ in range(8)) / 8
            trace(f"pas {etape:>4}  texte appris {vue:.2f}  texte jamais vu {inedite:.2f}  {time.perf_counter() - debut:>3.0f} s")
        optimiseur.zero_grad()
        perte(modele, *lot(donnees[:coupe])).backward()
        optimiseur.step()
    return modele, regles, (vue, inedite)


if __name__ == "__main__":
    analyseur = argparse.ArgumentParser(description=__doc__)
    analyseur.add_argument("--pas", type=int, default=600)
    analyseur.add_argument("--debut", default="Le loup")
    options = analyseur.parse_args()
    modele, regles, _ = entrainer(options.pas)
    print("\n" + ecrire(modele, regles, options.debut))
