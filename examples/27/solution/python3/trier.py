"""Prépare un jeu d'entraînement : une ligne annotée par ligne en entrée, une conversation ou un refus en sortie, puis un bilan.

    TEST=test.jsonl MAX=20 MIN=10 python3 trier.py < brut.jsonl
"""
import collections
import json
import os
import re
import sys

CODES = ("S1", "S2", "R1", "R2", "R3", "A1", "A2", "P1", "P2", "C1", "B1", "N0")
SECRETS = ("password=", "passwd=", "token=", "secret=", "api_key=", "authorization: bearer ")
CONSIGNE = "Sort one server log line. Reply with one JSON object only."
TOURNURES_MIN = 3
MINUSCULES = str.maketrans("ABCDEFGHIJKLMNOPQRSTUVWXYZ", "abcdefghijklmnopqrstuvwxyz")


class Refus(Exception):
    pass


def simple(texte):
    return isinstance(texte, str) and texte != "" and not any(c < " " or c == "\x7f" or "\ud800" <= c <= "\udfff" for c in texte)


def urgence(code, ligne):
    return "none" if code == "N0" else "high" if ligne.startswith("prod-") else "low"


def tournure(ligne, cible):
    """Ce qui reste quand on retire ce qui varie : la machine, la cible et les nombres."""
    reste = ligne.split(" ", 1)[1]
    if cible:
        reste = reste.replace(cible, "{c}")
    return re.sub("[0-9]+", "0", reste.translate(MINUSCULES))


def lire(texte):
    try:
        e = json.loads(texte)
    except ValueError:
        raise Refus("json") from None
    if not isinstance(e, dict):
        raise Refus("json")
    ligne, fiche = e.get("ligne"), e.get("fiche")
    if not simple(ligne) or " " not in ligne or not isinstance(fiche, dict) or set(fiche) != {"code", "target", "urgency"} or not all(map(simple, fiche.values())):
        raise Refus("champ")
    if fiche["code"] not in CODES:
        raise Refus("code")
    if fiche["urgency"] != urgence(fiche["code"], ligne):
        raise Refus("urgence")
    if fiche["target"] not in ligne.split(" ", 1)[1]:
        raise Refus("cible")                                       # Apprendre à recopier, jamais à inventer.
    if any(s in ligne.translate(MINUSCULES) for s in SECRETS):
        raise Refus("secret")
    return ligne, fiche


def empreinte(texte):
    """FNV-1a, 32 bits : la même valeur dans tous les langages, et d'une année à l'autre."""
    h = 0x811C9DC5
    for o in texte.encode():
        h = (h ^ o) * 0x01000193 & 0xFFFFFFFF
    return h


class Tri:
    def __init__(self, interdites, maximum):
        self.interdites, self.maximum = interdites, maximum
        self.lignes, self.codes, self.nombre = set(), {}, collections.Counter()

    def garder(self, texte):
        ligne, fiche = lire(texte)
        t = tournure(ligne, fiche["target"])
        if t in self.interdites:
            raise Refus("fuite")
        if ligne in self.lignes:
            raise Refus("doublon")
        if self.codes.get(t, fiche["code"]) != fiche["code"]:
            raise Refus("contradiction")
        if self.nombre[t] == self.maximum:
            raise Refus("trop")
        self.lignes.add(ligne)
        self.codes[t] = fiche["code"]
        self.nombre[t] += 1
        reponse = json.dumps({c: fiche[c] for c in ("code", "target", "urgency")}, ensure_ascii=False)
        return fiche["code"], {"part": "validation" if empreinte(t) % 5 == 0 else "entrainement", "tournure": t,
                               "messages": [{"role": "system", "content": CONSIGNE}, {"role": "user", "content": ligne}, {"role": "assistant", "content": reponse}]}


def du_test(chemin):
    if not chemin:
        return set()
    with open(chemin, encoding="utf-8") as f:
        exemples = [json.loads(l) for l in f]
    return {tournure(e["ligne"], e["fiche"]["target"]) for e in exemples}


def main():
    try:
        tri = Tri(du_test(os.environ.get("TEST")), int(os.environ.get("MAX", 20)))
        minimum = int(os.environ.get("MIN", 10))
    except (OSError, ValueError, KeyError, TypeError, IndexError, AttributeError) as e:
        print(f"jeu de test ou réglage illisible : {e!r}", file=sys.stderr)
        return 2
    lues, refus, parts = 0, collections.Counter(), collections.Counter()
    exemples, formes = collections.Counter(), collections.defaultdict(set)
    for octets in sys.stdin.buffer:
        lues += 1
        try:
            code, garde = tri.garder(octets.decode("utf-8", "replace"))
            parts[garde["part"]] += 1
            if garde["part"] == "entrainement":
                exemples[code] += 1
                formes[code].add(garde["tournure"])
            print(json.dumps({"ligne": lues, **garde}, ensure_ascii=False))
        except Refus as r:
            refus[str(r)] += 1
            print(json.dumps({"ligne": lues, "refus": str(r)}))
    etat = ("vide" if not parts else "insuffisant" if any(exemples[c] < minimum for c in CODES)
            else "monotone" if any(len(formes[c]) < TOURNURES_MIN for c in CODES) else "pret")
    print(json.dumps({"bilan": {"lues": lues, "gardees": sum(parts.values()), "refus": refus, "entrainement": parts["entrainement"], "validation": parts["validation"],
                                "codes": {c: {"exemples": exemples[c], "tournures": len(formes[c])} for c in CODES}, "etat": etat}}))
    return 0


if __name__ == "__main__":
    sys.exit(main())
