"""Retirer une pièce et mesurer : à quoi servent les positions et les raccourcis ?"""
import sys

import gpt
import torch


class SansPosition(gpt.MiniGPT):
    def forward(self, ids):
        return self.tete(self.norme(self.blocs(self.jetons(ids))))


class BlocSansRaccourci(gpt.Bloc):
    def forward(self, x):
        return self.reflexion(self.norme2(self.attention(self.norme1(x))))


if __name__ == "__main__":
    variante = sys.argv[1] if len(sys.argv) > 1 else "complet"
    if variante == "positions":
        gpt.MiniGPT = SansPosition
    elif variante == "raccourcis":
        gpt.Bloc = BlocSansRaccourci
    torch.set_num_threads(2)
    _, _, (vue, inedite) = gpt.entrainer(200, trace=lambda _: None)
    print(f"{variante:<12} après 200 pas : texte appris {vue:.2f}, texte jamais vu {inedite:.2f}")
