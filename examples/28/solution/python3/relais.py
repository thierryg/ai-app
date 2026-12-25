"""Le relais d'un assistant documentaire : des versions scellées, un canari, des gardes, un journal que l'on peut rejouer.

    VERSIONS=versions ETAT=etat.json JOURNAL=journal.jsonl LLM_BASE_URL=http://… python3 relais.py < ordres.jsonl

Une ligne JSON entre, une ligne JSON sort : question, retour, rejouer, canari, promouvoir, revenir, etat.
"""
import hashlib
import json
import os
import pathlib
import sys
import urllib.error
import urllib.request

PIECES = ("prompt", "modele", "parametres", "index", "gardes", "jeu")


class Refus(Exception):
    pass


def empreinte(texte):
    return hashlib.sha256(texte.encode()).hexdigest()


def identifiant(pieces):
    """Une version est la somme de ses pièces : changer un octet de l'une change le nom de l'ensemble."""
    return empreinte("".join(f"{p}\n{empreinte(pieces[p])}\n" for p in PIECES))[:12]


def ouvrir(chemin):
    v = json.loads(chemin.read_text(encoding="utf-8"))
    if v["id"] != chemin.stem or identifiant(v["pieces"]) != v["id"]:
        raise ValueError(f"{chemin.name} : la version a été modifiée après avoir été scellée")
    p = v["pieces"]
    index = [json.loads(l) for l in p["index"].splitlines() if l.strip()]
    return {"id": v["id"], "prompt": p["prompt"], "modele": p["modele"], "parametres": json.loads(p["parametres"]), "gardes": json.loads(p["gardes"]),
            "index": [(i["id"], i["texte"], mots(i["texte"])) for i in index]}


def minuscules(texte):
    """A à Z seulement : le même résultat dans tous les langages."""
    return "".join(chr(ord(c) + 32) if "A" <= c <= "Z" else c for c in texte)


def mots(texte):
    """Suites de lettres et de chiffres ASCII, ou d'octets non ASCII, d'au moins quatre octets."""
    propre = bytes(o if o >= 128 or chr(o).isalnum() else 32 for o in minuscules(texte).encode())
    return {m for m in propre.split(b" ") if len(m) >= 4}


def fnv(texte):
    h = 2166136261
    for o in texte.encode():
        h = (h ^ o) * 16777619 & 0xFFFFFFFF
    return h


class Relais:
    def __init__(self, env):
        self.versions = {c.stem: ouvrir(c) for c in sorted(pathlib.Path(env["VERSIONS"]).glob("*.json"))}
        self.chemin, self.journal, self.url = pathlib.Path(env["ETAT"]), pathlib.Path(env["JOURNAL"]), env["LLM_BASE_URL"].rstrip("/")
        self.minimum, self.marge = int(env.get("MINIMUM", "20")), float(env.get("MARGE", "0.1"))
        self.etat = json.loads(self.chemin.read_text(encoding="utf-8"))
        for v in (self.etat["stable"], self.etat.get("canari")):
            if v is not None and v not in self.versions:
                raise ValueError(f"version {v} introuvable")
        self.traces = {}
        if self.journal.exists():
            for l in self.journal.read_text(encoding="utf-8").splitlines():
                e = json.loads(l)
                self.traces[e["trace"]] = e
        self.compteurs, self.essai = {}, {}

    # --- Les versions en service ---

    def enregistrer(self, **changements):
        self.etat.update(changements)
        self.essai = {}                                            # Une nouvelle comparaison commence.
        provisoire = self.chemin.with_name(self.chemin.name + ".tmp")
        provisoire.write_text(json.dumps(self.etat) + "\n", encoding="utf-8")
        provisoire.replace(self.chemin)
        return dict(self.etat)

    def choisir(self, utilisateur):
        """La même personne reste du même côté. Augmenter la part ne fait qu'ajouter des personnes."""
        return self.etat["canari"] if self.etat.get("canari") and fnv(utilisateur) % 100 < self.etat["part"] else self.etat["stable"]

    def compter(self, version, cle, essai=0):
        c = self.compteurs.setdefault(version, dict.fromkeys(("demandes", "gardes", "mauvais", "pannes", "modele_inattendu", "jetons"), 0))
        c[cle] += essai or 1

    def surveiller(self):
        """Le canari échoue-t-il nettement plus que la version stable, pendant la même période ?"""
        canari, stable = self.etat.get("canari"), self.etat["stable"]
        if not canari:
            return None
        (n, rates), (n0, rates0) = self.essai.get(canari, (0, 0)), self.essai.get(stable, (0, 0))
        if n < self.minimum or n0 == 0 or rates / n <= rates0 / n0 + self.marge:
            return None
        self.enregistrer(canari=None, part=0)
        return f"retour arrière : {canari} échoue {rates} fois sur {n}, {stable} {rates0} fois sur {n0}"

    def mesurer(self, version, demande, echec):
        n, r = self.essai.get(version, (0, 0))
        self.essai[version] = (n + demande, r + echec)

    # --- Une question ---

    def preparer(self, v, question):
        """Tout ce qui part vers le modèle, reconstruit à l'identique depuis la version et la question."""
        q = mots(question)
        notes = sorted(((-len(q & m), i) for i, (_, _, m) in enumerate(v["index"]) if q & m))[:v["parametres"]["passages"]]
        passages = [v["index"][i] for _, i in notes]
        return [p[0] for p in passages], "Passages :\n" + "".join(f"[{i}] {t}\n" for i, t, _ in passages) + f"\nQuestion : {question}"

    def appeler(self, v, utilisateur):
        corps = {"model": v["modele"], "temperature": v["parametres"]["temperature"], "max_tokens": v["parametres"]["max_tokens"],
                 "messages": [{"role": "system", "content": v["prompt"]}, {"role": "user", "content": utilisateur}]}
        r = urllib.request.Request(self.url + "/chat/completions", json.dumps(corps).encode(), {"Content-Type": "application/json"})
        with urllib.request.urlopen(r, timeout=60) as reponse:
            d = json.load(reponse)
        return d["choices"][0]["message"]["content"], d["model"], d["usage"]["prompt_tokens"] + d["usage"]["completion_tokens"]

    def repondre(self, question, utilisateur):
        v = self.versions[self.choisir(utilisateur)]
        g = v["gardes"]
        e = {"trace": f"t{len(self.traces) + 1}", "version": v["id"], "personne": f"{fnv(utilisateur):08x}", "question": question,
             "passages": [], "demande": None, "brut": None, "modele": None, "jetons": 0, "garde": None}
        if len(question) > g["longueur_max"]:
            e["garde"], e["question"] = "entree : trop longue", question[:g["longueur_max"]]
        elif any(x in minuscules(question) for x in g["entree"]):
            e["garde"] = "entree : interdite"
        else:
            e["passages"], message = self.preparer(v, question)
            if not e["passages"]:
                e["garde"] = "entree : aucun passage"
            else:
                e["demande"] = empreinte(v["prompt"] + "\n" + message)
                try:
                    e["brut"], e["modele"], e["jetons"] = self.appeler(v, message)
                except (urllib.error.URLError, TimeoutError, ValueError, KeyError, IndexError, TypeError):
                    e["garde"] = "panne"
        sources = [i for i in e["passages"] if e["brut"] and f"[{i}]" in e["brut"]]
        if e["brut"] is not None:
            if any(x in minuscules(e["brut"]) for x in g["sortie"]):
                e["garde"] = "sortie : interdite"
            elif g["source"] and not sources:
                e["garde"] = "sortie : sans source"
        self.traces[e["trace"]] = e
        with self.journal.open("a", encoding="utf-8") as f:
            f.write(json.dumps(e, ensure_ascii=False) + "\n")

        self.compter(v["id"], "demandes")
        self.compter(v["id"], "jetons", e["jetons"]) if e["jetons"] else None
        if e["garde"]:
            self.compter(v["id"], "pannes" if e["garde"] == "panne" else "gardes")
        inattendu = e["modele"] is not None and e["modele"] != v["modele"]
        if inattendu:
            self.compter(v["id"], "modele_inattendu")
        self.mesurer(v["id"], 1, e["garde"] == "panne" or (e["garde"] or "").startswith("sortie"))
        r = {"trace": e["trace"], "version": v["id"], "reponse": g["repli"] if e["garde"] else e["brut"], "sources": [] if e["garde"] else sources, "garde": e["garde"]}
        if inattendu:
            r["alerte"] = f"modèle inattendu : {e['modele']} au lieu de {v['modele']}"
        return self.signaler(r)

    def signaler(self, r):
        evenement = self.surveiller()
        return r | {"evenement": evenement} if evenement else r

    # --- Les autres ordres ---

    def trace(self, t):
        if t not in self.traces:
            raise Refus("trace inconnue")
        return self.traces[t]

    def noter(self, t, avis):
        e = self.trace(t)
        if avis not in ("bon", "mauvais"):
            raise Refus("avis : bon ou mauvais")
        if e.get("avis"):
            raise Refus("trace déjà notée")
        e["avis"] = avis                                           # En mémoire seulement : le journal ne se réécrit pas.
        if avis == "mauvais":
            self.compter(e["version"], "mauvais")
            if not e["garde"]:                                     # Une réponse déjà comptée en échec ne l'est pas deux fois.
                self.mesurer(e["version"], 0, 1)
        return self.signaler({"note": t, "avis": avis})

    def rejouer(self, t):
        e = self.trace(t)
        if e["demande"] is None:
            raise Refus("aucun appel au modèle à rejouer")
        if e["version"] not in self.versions:
            raise Refus(f"version {e['version']} introuvable")
        v = self.versions[e["version"]]
        passages, message = self.preparer(v, e["question"])
        r = {"rejeu": t, "version": v["id"], "meme_demande": passages == e["passages"] and empreinte(v["prompt"] + "\n" + message) == e["demande"]}
        try:
            apres, modele, _ = self.appeler(v, message)
        except (urllib.error.URLError, TimeoutError, ValueError, KeyError, IndexError, TypeError):
            raise Refus("panne") from None
        return r | {"meme_modele": modele == e["modele"], "meme_reponse": apres == e["brut"], "avant": e["brut"], "apres": apres}

    def ordre(self, o):
        if not isinstance(o, dict):
            raise Refus("ordre inconnu")
        if isinstance(o.get("question"), str) and isinstance(o.get("utilisateur"), str) and o["question"].strip():
            return self.repondre(o["question"], o["utilisateur"])
        if isinstance(o.get("retour"), str):
            return self.noter(o["retour"], o.get("avis"))
        if isinstance(o.get("rejouer"), str):
            return self.rejouer(o["rejouer"])
        if isinstance(o.get("canari"), str):
            part = o.get("part")
            if o["canari"] not in self.versions:
                raise Refus("version inconnue")
            if o["canari"] == self.etat["stable"]:
                raise Refus("cette version est déjà en service")
            if not isinstance(part, int) or isinstance(part, bool) or not 1 <= part <= 99:
                raise Refus("part : de 1 à 99")
            return self.enregistrer(canari=o["canari"], part=part)
        if o.get("promouvoir") is True:
            if not self.etat.get("canari"):
                raise Refus("aucun canari")
            return self.enregistrer(stable=self.etat["canari"], precedente=self.etat["stable"], canari=None, part=0)
        if o.get("revenir") is True:
            if self.etat.get("canari"):
                return self.enregistrer(canari=None, part=0)
            if not self.etat.get("precedente"):
                raise Refus("aucune version précédente")
            return self.enregistrer(stable=self.etat["precedente"], precedente=self.etat["stable"])
        if o.get("etat") is True:
            return {"stable": self.etat["stable"], "canari": self.etat.get("canari"), "part": self.etat["part"], "versions": self.compteurs}
        raise Refus("ordre inconnu")


def main():
    try:
        relais = Relais(os.environ)
    except (OSError, ValueError, KeyError, TypeError) as e:
        print(f"démarrage refusé : {e}", file=sys.stderr)
        return 2
    for ligne in sys.stdin.buffer:
        try:
            r = relais.ordre(json.loads(ligne))
        except Refus as e:
            r = {"erreur": str(e)}
        except ValueError:
            r = {"erreur": "json"}
        print(json.dumps(r, ensure_ascii=False), flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
