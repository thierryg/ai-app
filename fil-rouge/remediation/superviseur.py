"""Un superviseur d'agents : il décide, il compte, il arrête, il sait annuler. Une ligne JSON entre, une ligne JSON sort.

    POLITIQUE=politique.json JOURNAL=journal.jsonl python3 superviseur.py < ordres.jsonl

Le journal est la seule mémoire. Au démarrage, on le relit : l'état se refait, arrêt d'urgence compris.
"""
import json
import os
import pathlib
import sys

FAIRE, DEMANDER, REFUSER = "faire", "demander", "refuser"
CLASSES = ("lecture", "reversible", "irreversible")
NIVEAUX = {1: (DEMANDER, REFUSER, REFUSER), 2: (FAIRE, DEMANDER, REFUSER), 3: (FAIRE, DEMANDER, DEMANDER),
           4: (FAIRE, FAIRE, DEMANDER), 5: (FAIRE, FAIRE, FAIRE)}


class Erreur(Exception):
    pass


def permis(cible, perimetre):
    """« web-* » couvre web-1 ; « base » ne couvre que base. Un périmètre vide ne couvre rien."""
    return any(cible.startswith(p[:-1]) if p.endswith("*") else cible == p for p in perimetre)


class Superviseur:
    def __init__(self, politique, journal):
        self.politique, self.journal = politique, journal
        self.agents = {n: {"niveau": a["niveau"], "suite": 0, "incidents": 0} for n, a in politique["agents"].items()}
        self.missions, self.actions, self.arret = {}, [], None
        if journal.exists():
            for i, l in enumerate(journal.read_bytes().split(b"\n"), 1):
                try:
                    if l:
                        self.appliquer(json.loads(l))
                except (ValueError, LookupError):                  # Un trou dans la mémoire : on ne surveille pas les yeux à moitié fermés.
                    print(f"journal illisible, ligne {i}", file=sys.stderr)
                    sys.exit(2)

    def classe(self, outil):
        return self.politique["outils"].get(outil, {}).get("classe")

    # ---- L'état ne change qu'ici, à partir d'un fait écrit ----
    def appliquer(self, f):
        genre = f["fait"]
        if genre == "mission":
            self.missions[f["mission"]] = {"agent": f["agent"], "debut": f["t"], "etat": "ouverte", "jetons": 0, "actions": 0, "vus": {}}
        elif genre == "action":
            m = self.missions[f["mission"]]
            m["jetons"] += f["jetons"]
            m["actions"] += 1
            m["vus"][f["signature"]] = m["vus"].get(f["signature"], 0) + 1
            etat = {FAIRE: "permise", DEMANDER: "attente"}.get(f["verdict"], "refusee")
            self.actions.append({k: f[k] for k in ("mission", "outil", "cible")} | {"etat": etat})
        elif genre == "accord":
            self.actions[f["numero"] - 1]["etat"] = "permise" if f["oui"] else "refusee"
        elif genre == "resultat":
            a = self.actions[f["numero"] - 1]
            a["etat"] = "faite" if f["ok"] else "ratee"
            a["avant"] = f["avant"]
            if f["ok"] and self.classe(a["outil"]) != "lecture":
                m = self.missions[a["mission"]]                    # Le monde a changé : relire n'est plus tourner en rond. Refaire, si.
                m["vus"] = {s: n for s, n in m["vus"].items() if self.classe(s.split(" ")[0]) != "lecture"}
        elif genre == "annulee":
            self.actions[f["numero"] - 1]["etat"] = "annulee" if f["ok"] else "faite"
        elif genre == "fin":
            m = self.missions[f["mission"]]
            m["etat"] = f["etat"]
            a = self.agents[m["agent"]]
            a["suite"] = a["suite"] + 1 if f["etat"] == "reussie" else 0
        elif genre == "incident":
            a = self.agents[f["agent"]]
            a.update(niveau=max(1, a["niveau"] - 1), suite=0, incidents=a["incidents"] + 1)
        elif genre == "niveau":
            self.agents[f["agent"]].update(niveau=f["vers"], suite=0)
        elif genre == "arret":
            self.arret = f["par"]
        elif genre == "reprise":
            self.arret = None

    def noter(self, **f):
        with self.journal.open("a", encoding="utf-8") as j:        # D'abord écrire, ensuite agir.
            j.write(json.dumps(f, ensure_ascii=False) + "\n")
        self.appliquer(f)

    # ---- Les ordres ----
    def mission(self, nom, *etats):
        if nom not in self.missions:
            raise Erreur("mission inconnue")
        m = self.missions[nom]
        if etats and m["etat"] not in etats:
            raise Erreur(f"mission {m['etat']}")
        return m

    def action(self, numero, etat):
        if isinstance(numero, bool) or not isinstance(numero, int) or not 1 <= numero <= len(self.actions):
            raise Erreur("action inconnue")
        a = self.actions[numero - 1]
        if a["etat"] != etat:
            raise Erreur(f"action {a['etat']}")
        return a

    def ouvrir(self, o):
        if self.arret:
            raise Erreur(f"arrêt d'urgence, par {self.arret}")
        if o["agent"] not in self.agents:
            raise Erreur("agent inconnu")
        if o["ouvrir"] in self.missions:
            raise Erreur("mission déjà ouverte")
        self.noter(fait="mission", t=o["t"], mission=o["ouvrir"], agent=o["agent"])
        return {"niveau": self.agents[o["agent"]]["niveau"]}

    def juger(self, m, o, signature):
        """Un verdict et sa raison. Du plus grave au plus fin : la première règle qui répond a raison."""
        agent, regles = self.agents[m["agent"]], self.politique["agents"][m["agent"]]
        classe, budget = self.classe(o["outil"]), regles["budget"]
        if m["actions"] + 1 > budget["actions"]:
            return "arreter", "budget : actions"
        if m["jetons"] + o.get("jetons", 0) > budget["jetons"]:
            return "arreter", "budget : jetons"
        if o["t"] - m["debut"] > budget["secondes"]:
            return "arreter", "budget : temps"
        if m["vus"].get(signature, 0) + 1 >= self.politique["boucle"]:
            return "arreter", "boucle"
        if classe is None:
            return REFUSER, "outil inconnu"
        if not permis(o["cible"], regles["perimetre"] + (regles.get("voir", []) if classe == "lecture" else [])):
            return REFUSER, "hors du périmètre"
        verdict = NIVEAUX[agent["niveau"]][CLASSES.index(classe)]
        return verdict, "" if verdict == FAIRE else f"niveau {agent['niveau']}, action {classe}"

    def agir(self, o):
        m = self.mission(o["agir"], "ouverte")
        signature = f"{o['outil']} {o['cible']} {o.get('arguments', '')}"
        verdict, raison = self.juger(m, o, signature)
        self.noter(fait="action", t=o["t"], mission=o["agir"], outil=o["outil"], cible=o["cible"], arguments=o.get("arguments", ""),
                   jetons=o.get("jetons", 0), signature=signature, verdict=verdict, raison=raison)
        numero = len(self.actions)
        if verdict == "arreter":
            self.noter(fait="fin", t=o["t"], mission=o["agir"], etat="arretee")
        return {"numero": numero, "verdict": verdict, "raison": raison}

    def accorder(self, o):
        a = self.action(o["accord"], "attente")
        self.mission(a["mission"], "ouverte")
        self.noter(fait="accord", t=o["t"], numero=o["accord"], oui=o["oui"], par=o["par"])
        return {"verdict": FAIRE if o["oui"] else REFUSER}

    def resultat(self, o):
        self.action(o["resultat"], "permise")                      # Même après un arrêt : ce qui est parti doit être raconté.
        self.noter(fait="resultat", t=o["t"], numero=o["resultat"], ok=o["ok"], avant=o.get("avant", ""))
        return {"note": True}

    def plan(self, nom):
        """Ce qu'il faut défaire, du dernier au premier. L'état d'avant voyage avec chaque ligne."""
        gestes, restent = [], []
        for i, a in reversed(list(enumerate(self.actions, 1))):
            if a["mission"] == nom and a["etat"] == "faite" and self.classe(a["outil"]) != "lecture":
                if self.classe(a["outil"]) == "reversible":
                    gestes.append({"numero": i, "outil": self.politique["outils"][a["outil"]]["inverse"], "cible": a["cible"], "avant": a["avant"]})
                else:
                    restent.append({"numero": i, "outil": a["outil"], "cible": a["cible"]})
        return gestes, restent

    def annuler(self, o):
        self.mission(o["annuler"])
        gestes, restent = self.plan(o["annuler"])
        return {"gestes": gestes, "irreversibles": restent}

    def annulee(self, o):
        a = self.action(o["annulee"], "faite")
        if self.classe(a["outil"]) != "reversible":
            raise Erreur("action irréversible")
        self.noter(fait="annulee", t=o["t"], numero=o["annulee"], ok=o["ok"])
        return {"reste": len(self.plan(a["mission"])[0])}

    def fermer(self, o):
        self.mission(o["fermer"], "ouverte")
        if any(a["mission"] == o["fermer"] and a["etat"] in ("attente", "permise") for a in self.actions):
            raise Erreur("une action est encore en cours")
        self.noter(fait="fin", t=o["t"], mission=o["fermer"], etat="reussie" if o["reussie"] else "ratee")
        return {"etat": self.missions[o["fermer"]]["etat"]}

    def incident(self, o):
        """Un dégât constaté après coup, même sur une mission « réussie ». L'agent descend d'un niveau, sans discussion."""
        m = self.mission(o["incident"])
        self.noter(fait="incident", t=o["t"], mission=o["incident"], agent=m["agent"], quoi=o["quoi"])
        return {"agent": m["agent"], "niveau": self.agents[m["agent"]]["niveau"]}

    def promouvoir(self, o):
        """Monter d'un seul niveau, avec un nom, et seulement après assez de missions réussies de suite."""
        if o["promouvoir"] not in self.agents:
            raise Erreur("agent inconnu")
        a, regle = self.agents[o["promouvoir"]], self.politique["promotion"]
        plafond = self.politique["agents"][o["promouvoir"]]["plafond"]
        if a["niveau"] >= plafond:
            raise Erreur(f"plafond atteint : {plafond}")
        if a["suite"] < regle["reussites"]:
            raise Erreur(f"{a['suite']} réussites de suite, il en faut {regle['reussites']}")
        self.noter(fait="niveau", t=o["t"], agent=o["promouvoir"], vers=a["niveau"] + 1, par=o["par"])
        return {"niveau": a["niveau"]}

    def arreter(self, o):
        """Tout s'arrête. On rend ce qui est déjà parti : personne ne sait encore comment cela finira."""
        self.noter(fait="arret", t=o["t"], par=o["arreter"], motif=o["motif"])
        ouvertes = [n for n, m in self.missions.items() if m["etat"] == "ouverte"]
        for n in ouvertes:
            self.noter(fait="fin", t=o["t"], mission=n, etat="arretee")
        return {"arretees": ouvertes, "en_cours": [i for i, a in enumerate(self.actions, 1) if a["etat"] == "permise"]}

    def reprendre(self, o):
        if not self.arret:
            raise Erreur("aucun arrêt en cours")
        if o["reprendre"] == self.arret:
            raise Erreur("une autre personne doit décider de la reprise")
        self.noter(fait="reprise", t=o["t"], par=o["reprendre"])
        return {"repris": True}

    def etat(self, _):
        return {"arret": self.arret, "agents": self.agents, "missions": {n: m["etat"] for n, m in self.missions.items()}}

    def traiter(self, ligne):
        ordres = {"ouvrir": self.ouvrir, "agir": self.agir, "accord": self.accorder, "resultat": self.resultat, "annuler": self.annuler, "annulee": self.annulee,
                  "fermer": self.fermer, "incident": self.incident, "promouvoir": self.promouvoir, "arreter": self.arreter, "reprendre": self.reprendre, "etat": self.etat}
        try:
            o = json.loads(ligne)
            nom = next((n for n in ordres if n in o), None) if isinstance(o, dict) else None
            if nom is None:
                raise Erreur("ordre inconnu")
            valider(nom, o)
            return ordres[nom](o)
        except Erreur as e:
            return {"erreur": str(e)}
        except json.JSONDecodeError:
            return {"erreur": "ordre illisible"}


ENTIER, TEXTE, BOOLEEN = "entier", "texte", "booleen"
CHAMPS = {"ouvrir": {"ouvrir": TEXTE, "agent": TEXTE}, "agir": {"agir": TEXTE, "outil": TEXTE, "cible": TEXTE}, "accord": {"accord": ENTIER, "oui": BOOLEEN, "par": TEXTE},
          "resultat": {"resultat": ENTIER, "ok": BOOLEEN}, "annuler": {"annuler": TEXTE}, "annulee": {"annulee": ENTIER, "ok": BOOLEEN}, "fermer": {"fermer": TEXTE, "reussie": BOOLEEN},
          "incident": {"incident": TEXTE, "quoi": TEXTE}, "promouvoir": {"promouvoir": TEXTE, "par": TEXTE}, "arreter": {"arreter": TEXTE, "motif": TEXTE}, "reprendre": {"reprendre": TEXTE}, "etat": {}}
SANS_HEURE = ("annuler", "etat")
FACULTATIFS = {"agir": {"arguments": TEXTE, "jetons": ENTIER}, "resultat": {"avant": TEXTE}}


def valider(nom, o):
    """Un superviseur qui devine se trompe. Champ absent, mal typé, vide ou négatif : refusé, et rien n'est écrit."""
    champs = CHAMPS[nom] | ({} if nom in SANS_HEURE else {"t": ENTIER})
    champs |= {c: v for c, v in FACULTATIFS.get(nom, {}).items() if c in o}
    for c, genre in champs.items():
        v = o.get(c)
        bon = {ENTIER: isinstance(v, int) and not isinstance(v, bool) and v >= 0, TEXTE: isinstance(v, str) and (v != "" or c in ("arguments", "avant")), BOOLEEN: isinstance(v, bool)}[genre]
        if not bon:
            raise Erreur(f"champ invalide : {c}")


def main():
    politique = json.loads(pathlib.Path(os.environ["POLITIQUE"]).read_text(encoding="utf-8"))
    s = Superviseur(politique, pathlib.Path(os.environ["JOURNAL"]))
    for ligne in sys.stdin.buffer:
        if ligne.strip():
            print(json.dumps(s.traiter(ligne.decode("utf-8", "replace")), ensure_ascii=False), flush=True)


if __name__ == "__main__":
    main()
