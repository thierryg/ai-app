"""Un assistant qui regarde une image, écoute une question et répond à voix haute. En temps réel, avec un micro et un haut-parleur simulés.

    LLM_BASE_URL=… LLM_MODEL=… python3 assistant.py question.json [--trace trace.json]

Le meneur (solution/python3) décide. Ce programme exécute ses ordres : il transcrit, il demande, il parle, il se tait."""
import argparse
import base64
import json
import os
import pathlib
import queue
import sys
import threading
import time
import urllib.request

import numpy as np

import voix

ICI = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(ICI.parents[1] / "solution" / "python3"))
from meneur import Meneur  # noqa: E402

REGLES = json.loads((ICI.parents[1] / "donnees" / "conversation.json").read_text(encoding="utf-8")) | {"trame_ms": 32}
CONSIGNE = """Tu réponds à voix haute à une personne. Une ou deux phrases courtes. Pas de liste, pas de symbole, pas de mise en forme."""
IMAGE = " Si l'image ne montre pas la réponse, dis-le. N'invente ni nombre ni nom."


class Assistant:
    def __init__(self, scenario, regles=REGLES, taille="base"):
        self.s, self.taille, self.meneur = scenario, taille, Meneur(regles)
        self.file, self.verrou, self.depart = queue.Queue(), threading.Lock(), time.monotonic()
        self.a_dire, self.coupes, self.trace, self.fini = queue.Queue(), set(), [], threading.Event()
        self.micro = [np.zeros(voix.TRAME, np.float32)] * 6    # Ce que le micro a entendu, trame par trame.
        self.a_venir = []                                      # Les répliques qui attendent leur moment.

    def signaler(self, **evenement):
        with self.verrou:                                      # L'heure est donnée ici : les événements restent dans l'ordre.
            self.file.put(evenement | {"t": int((time.monotonic() - self.depart) * 1000)})

    # ---- Le micro : une trame toutes les 32 ms, qu'il y ait quelqu'un ou non ----
    def ecouter(self):
        i = 0
        while not self.fini.is_set():
            time.sleep(max(0, self.depart + (i + 1) * 0.032 - time.monotonic()))
            trame, probabilite = self.a_venir.pop(0) if self.a_venir else (np.zeros(voix.TRAME, np.float32), 0.0)
            self.micro.append(trame)
            with self.verrou:                                  # L'heure d'une trame est sa place dans l'enregistrement.
                self.file.put({"type": "son", "t": i * 32, "voix": round(min(1.0, probabilite), 3)})
            i += 1

    def dire_au_micro(self, replique):
        son = voix.parler(replique["texte"], "upmc", replique.get("personne", 0), self.s.get("vivante", True))
        son = np.pad(son, (0, -len(son) % voix.TRAME))
        self.a_venir += list(zip(son.reshape(-1, voix.TRAME), voix.presence(son)))

    # ---- Les ordres du meneur ----
    def transcrire(self, o):
        def travail():
            debut, fin = max(0, o["debut"] // 32 - 3), o["fin"] // 32 + 4       # Un peu d'avance : la première consonne est faible.
            try:
                texte, silence, _ = voix.transcrire(np.concatenate(self.micro[6 + debut:6 + fin]), self.taille, indice=self.s.get("vocabulaire"))
                self.signaler(type="texte", tour=o["tour"], texte=texte, silence=silence)
            except Exception:                                  # Quelle que soit la panne, la personne doit entendre quelque chose.
                self.signaler(type="panne", tour=o["tour"])
        threading.Thread(target=travail, daemon=True).start()

    def demander(self, o):
        def travail():
            messages = [{"role": "system", "content": CONSIGNE + (IMAGE if self.s.get("image") else "")}]
            for i, m in enumerate(o["messages"]):
                contenu = m["texte"]
                if i == 0 and self.s.get("image"):             # L'image est jointe une fois, à la première question gardée.
                    donnees = base64.b64encode(pathlib.Path(self.s["image"]).read_bytes()).decode()
                    contenu = [{"type": "image_url", "image_url": {"url": "data:image/png;base64," + donnees}}, {"type": "text", "text": contenu}]
                messages.append({"role": m["role"], "content": contenu})
            corps = {"model": os.environ.get("LLM_MODEL", "modele"), "messages": messages, "stream": True, "temperature": 0, "max_tokens": 200}
            entetes = {"Content-Type": "application/json", "Authorization": "Bearer " + os.environ.get("LLM_API_KEY", "")}
            try:
                with urllib.request.urlopen(urllib.request.Request(os.environ["LLM_BASE_URL"] + "/chat/completions", json.dumps(corps).encode(), entetes), timeout=60) as r:
                    for ligne in r:
                        if o["tour"] in self.coupes:           # Fermer la connexion arrête aussi le modèle : il ne travaille plus pour rien.
                            return
                        if ligne.startswith(b"data: {") and (c := json.loads(ligne[6:])["choices"]) and (texte := c[0]["delta"].get("content")):
                            self.signaler(type="jeton", tour=o["tour"], texte=texte)
                self.signaler(type="fin", tour=o["tour"])
            except (OSError, ValueError, KeyError):
                self.signaler(type="panne", tour=o["tour"])
        threading.Thread(target=travail, daemon=True).start()

    # ---- Le haut-parleur : une phrase est préparée pendant que l'on entend la précédente ----
    def preparer(self, prets):
        while True:
            o = self.a_dire.get()
            if o["tour"] not in self.coupes:
                prets.put((o, voix.parler(o["texte"])))

    def jouer(self, prets):
        while True:
            o, son = prets.get()
            if o["tour"] in self.coupes:
                continue
            duree = len(son) * 1000 // voix.CADENCE
            self.signaler(type="lecture", tour=o["tour"], phrase=o["phrase"], etat="debut", duree=duree)
            for r in self.s["repliques"]:                      # Quelqu'un reprend la parole pendant la réponse.
                if r.get("coupe_a") and not r.get("dite") and o["phrase"] == 1:
                    r["dite"] = True
                    threading.Timer(r["coupe_a"] / 1000, self.dire_au_micro, [r]).start()
            fin = time.monotonic() + duree / 1000
            while time.monotonic() < fin and o["tour"] not in self.coupes:
                time.sleep(0.01)
            if o["tour"] not in self.coupes:
                self.signaler(type="lecture", tour=o["tour"], phrase=o["phrase"], etat="fin")

    def converser(self, montrer=print, limite=90):
        voix.parler("Bonjour.")                                # Les modèles se chargent avant la première question, pas pendant.
        voix.parler("Bonjour.", "upmc", 0)
        voix.transcrire(np.zeros(voix.CADENCE, np.float32), self.taille)
        self.dire_au_micro(self.s["repliques"][0])
        prets, reste = queue.Queue(), len(self.s["repliques"])
        self.depart = time.monotonic()
        for cible, arguments in ((self.ecouter, ()), (self.preparer, (prets,)), (self.jouer, (prets,))):
            threading.Thread(target=cible, args=arguments, daemon=True).start()
        while time.monotonic() - self.depart < limite:
            e = self.file.get()
            e["t"] = max(e["t"], self.meneur.t)
            for o in self.meneur.traiter(json.dumps(e)):
                self.trace.append(o)
                montrer(raconter(o))
                nom = o["ordre"]
                if nom == "transcrire":
                    self.transcrire(o)
                elif nom == "demander":
                    self.demander(o)
                elif nom == "dire":
                    self.a_dire.put(o)
                elif nom == "taire":
                    self.coupes.add(o["tour"])
                if nom in ("fini", "ignorer") or nom == "taire":
                    reste -= 1
                if not reste and nom != "taire":
                    self.fini.set()
                    return self.trace
        self.fini.set()
        return self.trace


def raconter(o):
    details = {k: v for k, v in o.items() if k not in ("ordre", "t", "tour", "messages")}
    if o["ordre"] == "demander":
        details = {"question": o["messages"][-1]["texte"], "messages": len(o["messages"])}
    return f"{o['t'] / 1000:7.2f} s  {o['ordre']:11}" + "  ".join(f"{k} : {v}" for k, v in details.items())


if __name__ == "__main__":
    a = argparse.ArgumentParser()
    a.add_argument("scenario")
    a.add_argument("--oreille", default="base", choices=["tiny", "base", "small"])
    a.add_argument("--trace")
    options = a.parse_args()
    scenario = json.loads(pathlib.Path(options.scenario).read_text(encoding="utf-8"))
    if scenario.get("image"):
        scenario["image"] = str(pathlib.Path(options.scenario).parent / scenario["image"])
    trace = Assistant(scenario, taille=options.oreille).converser()
    if options.trace:
        pathlib.Path(options.trace).write_text(json.dumps(trace, ensure_ascii=False, indent=1), encoding="utf-8")
