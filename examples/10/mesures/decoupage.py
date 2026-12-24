"""Effet du découpage sur la recherche : 30 questions, 10 documents, une recherche par mots (BM25).

python3 decoupage.py
"""
import collections
import importlib.util
import json
import math
import pathlib
import re
import unicodedata

ICI = pathlib.Path(__file__).parent
module = importlib.util.spec_from_file_location("decouper", ICI.parent / "exemples-cours/04_decouper.py")
decouper = importlib.util.module_from_spec(module)
module.loader.exec_module(decouper)
TITRES = {}


def mots(texte):
    """Sans accents, sans le pluriel le plus simple, sans les mots d'une ou deux lettres."""
    texte = unicodedata.normalize("NFD", texte.lower())
    texte = "".join(c for c in texte if not unicodedata.combining(c))
    return [m.rstrip("s") for m in re.findall(r"[a-z0-9]+", texte) if len(m) > 2 or m.isdigit()]


class Bm25:
    def __init__(self, fragments, k1=1.2, b=0.75):
        self.sacs = [collections.Counter(mots(f)) for f in fragments]
        self.longueurs = [sum(s.values()) for s in self.sacs]
        moyenne = sum(self.longueurs) / len(self.sacs)
        presence = collections.Counter(m for s in self.sacs for m in s)
        self.idf = {m: math.log(1 + (len(self.sacs) - n + 0.5) / (n + 0.5)) for m, n in presence.items()}
        self.norme = [k1 * (1 - b + b * longueur / moyenne) for longueur in self.longueurs]
        self.k1 = k1

    def chercher(self, question, n):
        def note(i):
            return sum(self.idf[m] * s * (self.k1 + 1) / (s + self.norme[i])
                       for m in mots(question) if (s := self.sacs[i][m]))
        return sorted(range(len(self.sacs)), key=lambda i: (-note(i), i))[:n]


def sans_titres(texte):
    return [f.split("\n", 1)[1] for f in decouper.par_titre(texte)]


STRATEGIES = {"document entier": lambda t: [t],
              "20 mots": lambda t: decouper.taille_fixe(t, 20),
              "40 mots": lambda t: decouper.taille_fixe(t, 40),
              "40 mots, 10 en commun": lambda t: decouper.taille_fixe(t, 40, 10),
              "120 mots": lambda t: decouper.taille_fixe(t, 120),
              "120 mots, 30 en commun": lambda t: decouper.taille_fixe(t, 120, 30),
              "par section, sans titre": sans_titres,
              "par section, avec titres": decouper.par_titre}


def contient(fragment, preuves):
    plat = " ".join(fragment.split()).lower()
    return all(preuve.lower() in plat for preuve in preuves)


def evaluer(decoupe, textes, questions):
    fragments = [f for t in textes for f in decoupe(t)]
    index, premier, trois, lus, impossibles = Bm25(fragments), 0, 0, 0, 0
    for question, preuves in questions:
        rangs = index.chercher(question, 3)
        bons = [contient(fragments[r], preuves) for r in rangs]
        premier, trois = premier + bons[0], trois + any(bons)
        impossibles += not any(contient(f, preuves) for f in fragments)
        lus += sum(len(fragments[r].split()) for r in rangs)
    return len(fragments), premier, trois, impossibles, lus / len(questions)


if __name__ == "__main__":
    textes = [f.read_text("utf-8").split("---\n", 2)[2] for f in sorted((ICI.parent / "donnees/propres").iterdir())]
    questions = json.loads((ICI / "questions.json").read_text("utf-8"))
    print(f"{'découpage':<27}fragments  au 1er rang  dans les 3  réponse coupée  mots lus")
    for nom, decoupe in STRATEGIES.items():
        total, premier, trois, impossibles, lus = evaluer(decoupe, textes, questions)
        print(f"{nom:<27}{total:>9}{premier:>13}{trois:>12}{impossibles:>16}{lus:>10.0f}")
