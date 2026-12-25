"""Le meneur d'une conversation vocale : à qui le tour, quelle phrase dire, quand se taire, et combien de temps a passé.
Il ne contient ni oreille, ni modèle, ni voix. Il lit ce qui arrive, une ligne JSON par événement, et donne des ordres."""
import json
import os
import pathlib
import sys

BLANCS, DECOR = " \t\r\n", "*#`"


class Erreur(Exception):
    pass


def mots(texte):
    return [m for m in texte.translate({ord(b): " " for b in BLANCS}).split(" ") if m]


class Tour:
    """Une question, et sa réponse. Il n'y en a jamais deux à la fois."""

    def __init__(self, numero, fin, t):
        self.numero, self.fin_parole, self.t_fin = numero, fin, t
        self.t_texte = self.t_dire = self.t_lecture = None
        self.reste, self.mots = "", []                         # Ce que le modèle a écrit, et qui n'est pas encore une phrase.
        self.phrases, self.finies, self.joue = [], 0, None     # joue : (phrase, début, durée).
        self.complet = False


class Meneur:
    def __init__(self, r):
        self.r, self.t = r, 0
        self.parole, self.voix, self.silence, self.debut, self.fin = False, 0, 0, 0, 0
        self.tour, self.numero, self.attendus, self.messages = None, 0, set(), []
        self.interrompus = self.ignores = 0

    # ---- À qui le tour ? ----
    def son(self, o):
        r, t = self.r, o["t"]
        parle = self.tour is not None and self.tour.joue is not None
        voix = o["voix"] >= (r["seuil_coupure"] if parle and not self.parole else r["seuil"])    # Il s'entend lui-même : on exige plus.
        if self.parole:
            if voix:
                self.silence, self.fin = 0, t + r["trame_ms"]
                return []
            self.silence += r["trame_ms"]
            return self.finir_parole(t) if self.silence >= r["silence_ms"] else []
        if not voix:
            self.voix = 0
            return []
        if self.voix == 0:
            self.debut = t
        self.voix += r["trame_ms"]
        if self.voix < (r["coupure_ms"] if self.tour else r["debut_ms"]):                        # Une toux ne coupe pas une réponse.
            return []
        self.parole, self.voix, self.silence, self.fin = True, 0, 0, t + r["trame_ms"]
        return self.interrompre(t) + [{"ordre": "ecouter", "t": t, "debut": self.debut}]

    def finir_parole(self, t):
        self.parole = False
        if self.fin - self.debut < self.r["parole_min_ms"]:
            return self.ignorer(t, "trop court")
        self.numero += 1
        self.tour = Tour(self.numero, self.fin, t)
        self.attendus.add(self.numero)
        return [{"ordre": "transcrire", "t": t, "tour": self.numero, "debut": self.debut, "fin": self.fin}]

    def ignorer(self, t, raison):
        self.ignores += 1
        return [{"ordre": "ignorer", "t": t, "raison": raison}]

    def interrompre(self, t):
        tour, self.tour = self.tour, None
        if tour is None:
            return []
        self.interrompus += 1
        entendu = " ".join(tour.phrases[:tour.finies])
        if tour.joue:                                          # La phrase coupée : autant de mots que de temps écoulé.
            phrase, debut, duree = tour.joue
            m = tour.phrases[phrase - 1].split(" ")
            n = min(len(m), len(m) * (t - debut) // duree)
            entendu = " ".join(([entendu] if entendu else []) + m[:n])
        self.retenir("assistant", entendu)
        return [{"ordre": "taire", "t": t, "tour": tour.numero, "entendu": entendu}]

    # ---- La mémoire : ce qui a été dit et entendu, pas ce qui a été écrit ----
    def retenir(self, role, texte):
        if not texte:
            return
        if self.messages and self.messages[-1]["role"] == role:
            self.messages[-1]["texte"] += " " + texte
        else:
            self.messages.append({"role": role, "texte": texte})
        while len(self.messages) > self.r["memoire"] or (self.messages and self.messages[0]["role"] != "user"):
            self.messages.pop(0)

    def texte(self, o):
        n, t, texte = o["tour"], o["t"], " ".join(mots(o["texte"]))
        if n not in self.attendus:
            return []
        self.attendus.discard(n)
        actuel = self.tour is not None and self.tour.numero == n
        bas = "".join(c.lower() if c.isascii() else c for c in texte)
        raison = ("vide" if not texte else "silence" if o["silence"] > self.r["silence_max"]
                  else "invention" if any(i in bas for i in self.r["inventions"]) else None)
        if raison:
            if actuel:
                self.tour = None
            return self.ignorer(t, raison)
        self.retenir("user", texte)
        if not actuel:                                         # La personne a repris la parole : son début de phrase compte encore.
            return []
        self.tour.t_texte = t
        return [{"ordre": "demander", "t": t, "tour": n, "messages": [dict(m) for m in self.messages]}]

    # ---- Du texte qui coule aux phrases à dire ----
    def jeton(self, o):
        tour = self.tour
        tour.reste += o["texte"]
        ordres = []
        while (i := next((i for i, c in enumerate(tour.reste) if c in BLANCS), -1)) >= 0:
            mot, tour.reste = tour.reste[:i], tour.reste[i + 1:]
            ordres += self.mot(mot, o["t"])
        return ordres

    def mot(self, mot, t):
        r, tour = self.r, self.tour
        mot = "".join(c for c in mot if c not in DECOR)
        if mot in ("", "-"):
            return []
        tour.mots.append(mot)
        n = len(tour.mots)
        numero = n == 1 and mot[:-1].isascii() and mot[:-1].isdigit()                             # « 1. » ouvre une liste.
        if mot.endswith((".", "!", "?", "…")) and mot not in r["abreviations"] and not numero and n >= r["mots_min"]:
            return self.dire(n, t)
        if n < (r["phrase_max"] if tour.phrases else r["premiere_max"]):
            return []
        virgules = [i + 1 for i, m in enumerate(tour.mots) if m[-1] in ",;:" and i + 1 >= r["mots_min"]]
        return self.dire(virgules[-1] if virgules else n, t)

    def dire(self, n, t):
        tour = self.tour
        phrase, tour.mots = " ".join(tour.mots[:n]), tour.mots[n:]
        tour.phrases.append(phrase)
        if tour.t_dire is None:
            tour.t_dire = t
        return [{"ordre": "dire", "t": t, "tour": tour.numero, "phrase": len(tour.phrases), "texte": phrase}]

    def fin_reponse(self, o):
        ordres = self.mot(self.tour.reste, o["t"])
        self.tour.reste = ""
        if self.tour.mots:
            ordres += self.dire(len(self.tour.mots), o["t"])
        if not self.tour.phrases:
            ordres += self.secourir(o["t"])
        self.tour.complet = True
        return ordres + self.clore(o["t"])

    def secourir(self, t):
        self.tour.mots, self.tour.reste = mots(self.r["secours"]), ""
        return self.dire(len(self.tour.mots), t)

    def panne(self, o):
        self.attendus.discard(self.tour.numero)
        if self.tour.t_texte is None:
            self.tour.t_texte = o["t"]
        ordres = self.secourir(o["t"])
        self.tour.complet = True
        return ordres

    # ---- La voix : ce qui est vraiment sorti du haut-parleur ----
    def lecture(self, o):
        tour, t = self.tour, o["t"]
        if o["etat"] == "debut":
            if tour.joue or o["phrase"] != tour.finies + 1 or o["phrase"] > len(tour.phrases):
                raise Erreur("lecture inattendue")
            tour.joue = (o["phrase"], t, o["duree"])
            if tour.t_lecture is not None:
                return []
            tour.t_lecture = t
            return [{"ordre": "latence", "t": t, "tour": tour.numero, "attente": tour.t_fin - tour.fin_parole, "transcription": tour.t_texte - tour.t_fin,
                     "modele": tour.t_dire - tour.t_texte, "voix": t - tour.t_dire, "total": t - tour.fin_parole}]
        if not tour.joue or tour.joue[0] != o["phrase"]:
            raise Erreur("lecture inattendue")
        tour.joue, tour.finies = None, tour.finies + 1
        return self.clore(t)

    def clore(self, t):
        tour = self.tour
        if not tour.complet or tour.finies < len(tour.phrases):
            return []
        self.retenir("assistant", " ".join(tour.phrases))
        self.tour = None
        return [{"ordre": "fini", "t": t, "tour": tour.numero}]

    # ---- Les événements ----
    CHAMPS = {"son": ("voix",), "texte": ("tour", "texte", "silence"), "jeton": ("tour", "texte"), "fin": ("tour",), "panne": ("tour",),
              "lecture": ("tour", "phrase", "etat")}

    def traiter(self, ligne):
        try:
            o = json.loads(ligne)
        except (ValueError, RecursionError):
            raise Erreur("illisible") from None
        genre = o.get("type") if isinstance(o, dict) else None
        if not isinstance(genre, str) or genre not in self.CHAMPS:
            raise Erreur("type inconnu")
        for c in ("t", *self.CHAMPS[genre], *(("duree",) if genre == "lecture" and o.get("etat") == "debut" else ())):
            v = o.get(c)
            if c == "texte":
                juste = isinstance(v, str)
            elif c == "etat":
                juste = v in ("debut", "fin")
            elif c in ("voix", "silence"):
                juste = type(v) in (int, float) and 0 <= v <= 1
            else:
                juste = type(v) is int and (0 if c == "t" else 1) <= v <= 1 << 53
            if not juste:
                raise Erreur(f"champ invalide : {c}")
        if o["t"] < self.t:
            raise Erreur("temps en arrière")
        self.t = o["t"]
        if genre == "son":
            return self.son(o)
        if genre == "texte":
            return self.texte(o)
        if self.tour is None or self.tour.numero != o["tour"]:
            return []                                          # Un tour déjà coupé : ses restes n'intéressent plus personne.
        if self.tour.t_texte is None and genre != "panne":
            raise Erreur("réponse avant la question")
        if self.tour.complet and genre != "lecture":
            raise Erreur("réponse déjà complète")
        return {"jeton": self.jeton, "fin": self.fin_reponse, "panne": self.panne, "lecture": self.lecture}[genre](o)


def main():
    r = json.loads(pathlib.Path(os.environ["CONVERSATION"]).read_text(encoding="utf-8"))
    if r["coupure_ms"] < r["parole_min_ms"]:                   # Sinon, un bruit couperait la réponse, puis serait ignoré : plus personne ne parlerait.
        print("coupure_ms doit valoir au moins parole_min_ms", file=sys.stderr)
        sys.exit(2)
    m = Meneur(r)
    for n, ligne in enumerate(sys.stdin.buffer, 1):
        if not ligne.strip():
            continue
        try:
            ordres = m.traiter(ligne.decode("utf-8", "replace"))
        except Erreur as e:
            ordres = [{"erreur": f"ligne {n} : {e}"}]
        for o in ordres:
            print(json.dumps(o, ensure_ascii=False), flush=True)
    print(json.dumps({"ordre": "bilan", "tours": m.numero, "interrompus": m.interrompus, "ignores": m.ignores}), flush=True)


if __name__ == "__main__":
    main()
