"""Quatre nuits de garde gardées de côté, plusieurs organisations : qui trouve les pannes, en combien de temps, pour combien de jetons ?

    LLM_BASE_URL=http://127.0.0.1:11700/v1 python3 comparer.py [organisations] [passages]
    organisations, séparées par des virgules : un_appel, agent, equipe, equipe_muette, debat      RELEVE=fichier garde chaque nuit
    REGLAGE=1 joue les quatre nuits qui ont servi à régler les consignes
"""
import collections
import concurrent.futures
import json
import os
import pathlib
import sys
import threading
import time
import urllib.request

ICI = pathlib.Path(__file__).resolve().parent
TOUTES = json.loads((ICI / "../donnees/nuits.json").read_text(encoding="utf-8"))
NUITS = TOUTES[:4] if os.environ.get("REGLAGE") else TOUTES[4:]        # Ce qui a servi à régler ne sert pas à mesurer.
CONSIGNES = json.loads((ICI / "../donnees/consignes.json").read_text(encoding="utf-8"))      # Les mêmes que l'atelier.
CONSIGNE, RAPPORT = CONSIGNES["lecteur"], CONSIGNES["schema_rapport"]
SERVICES = list(NUITS[0]["journaux"])
PREMIERE = {"type": "object", "additionalProperties": False, "required": ["premiere"], "properties": {"premiere": {"type": "string", "enum": SERVICES}}}
BILAN = {"type": "object", "additionalProperties": False, "required": ["services", "premiere"], "properties": {
    "services": {"type": "object", "additionalProperties": False, "required": SERVICES, "properties": dict.fromkeys(SERVICES, RAPPORT)}, "premiere": PREMIERE["properties"]["premiere"]}}
QUESTION = "Quel service est tombé en panne le premier cette nuit ?"


class Compteur:
    def __init__(self):
        self.verrou, self.appels, self.lus, self.ecrits = threading.Lock(), 0, 0, 0

    def modele(self, messages, schema=None, **options):
        corps = {"messages": messages, "temperature": 0, "max_tokens": 900} | options
        if schema:
            corps["response_format"] = {"type": "json_schema", "json_schema": {"name": "r", "strict": True, "schema": schema}}
        requete = urllib.request.Request(os.environ["LLM_BASE_URL"] + "/chat/completions", json.dumps(corps).encode(), {"Content-Type": "application/json"})
        with urllib.request.urlopen(requete, timeout=600) as r:
            d = json.load(r)
        with self.verrou:
            self.appels, self.lus, self.ecrits = self.appels + 1, self.lus + d["usage"]["prompt_tokens"], self.ecrits + d["usage"]["completion_tokens"]
        return d["choices"][0]["message"]

    def structure(self, texte, schema, consigne=CONSIGNE):
        return json.loads(self.modele([{"role": "system", "content": consigne}, {"role": "user", "content": texte}], schema)["content"])


# ---- Les organisations. Chacune rend {"services": {nom: {"cause": …}}, "premiere": nom} ----

def un_appel(c, journaux):
    """Pas d'agent du tout : on donne tout, on demande tout."""
    return c.structure("\n\n".join(f"### {s}\n{numeroter(j)}" for s, j in journaux.items()) + f"\n\nDonne la cause pour chaque service. {QUESTION}", BILAN)


def agent(c, journaux):
    """Un agent, deux outils, une seule conversation qui grossit."""
    outils = [{"type": "function", "function": {"name": "lire_journal", "description": "Rend le journal d'un service.", "parameters": {
        "type": "object", "properties": {"service": {"type": "string", "enum": SERVICES}}, "required": ["service"]}}},
        {"type": "function", "function": {"name": "terminer", "description": "Rend le bilan, quand tous les journaux sont lus.", "parameters": BILAN}}]
    messages = [{"role": "system", "content": CONSIGNE}, {"role": "user", "content": f"Donne la cause pour chacun des services : {', '.join(SERVICES)}. {QUESTION}"}]
    for _ in range(12):
        m = c.modele(messages, tools=outils)
        messages.append(m)
        for appel in m.get("tool_calls") or []:
            a = json.loads(appel["function"]["arguments"])
            if appel["function"]["name"] == "terminer":
                return a
            messages.append({"role": "tool", "tool_call_id": appel["id"], "content": numeroter(journaux[a["service"]]) if a.get("service") in journaux else "service inconnu"})
        if not m.get("tool_calls"):
            messages.append({"role": "user", "content": "Continue avec un outil, ou appelle terminer."})
    return {"services": {}, "premiere": None}


def lire(c, service, journal):
    r = c.structure(f"### {service}\n{numeroter(journal)}\n\nQuelle est la cause ?", RAPPORT)
    return r | {"heure": heure(r, journal)}


def numeroter(journal):
    return "\n".join(f"{n}| {ligne}" for n, ligne in enumerate(journal.split("\n"), 1))


def heure(rapport, journal):
    """Le modèle montre une ligne, le programme lit l'heure."""
    lignes = journal.split("\n")
    return lignes[rapport["ligne"] - 1][:8] if rapport["cause"] != "aucune" and 1 <= rapport["ligne"] <= len(lignes) else None


def en_parallele(f, journaux):
    with concurrent.futures.ThreadPoolExecutor(len(journaux)) as groupe:
        return dict(zip(journaux, groupe.map(lambda s: f(s, journaux[s]), journaux)))


def equipe(c, journaux, champs=("cause", "heure")):
    """Un lecteur par journal, tous à la fois. Le superviseur ne lit que leurs rapports."""
    rapports = en_parallele(lambda s, j: lire(c, s, j), journaux)
    resume = "\n".join(f"- {s} : " + ", ".join(f"{k} = {r[k] or 'inconnue'}" for k in champs) for s, r in rapports.items())
    return {"services": rapports, "premiere": c.structure(f"Rapports de vos lecteurs :\n{resume}\n\n{QUESTION}", PREMIERE)["premiere"]}


def equipe_muette(c, journaux):
    """La même équipe, mais les rapports oublient l'heure."""
    return equipe(c, journaux, ("cause",))


def debat(c, journaux):
    """Deux lecteurs par journal, avec deux méthodes. Un arbitre tranche s'ils diffèrent."""
    def deux(service, journal):
        texte = f"### {service}\n{numeroter(journal)}\n\n"
        a = c.structure(texte + "Quelle est la cause ?", RAPPORT)
        b = c.structure(texte + "Un collègue pense que ce service va bien. Cherche ce qui lui donne tort. Quelle est la cause ?", RAPPORT)
        if a["cause"] != b["cause"]:
            a = c.structure(texte + f"Deux lecteurs ne sont pas d'accord.\nA : {json.dumps(a)}\nB : {json.dumps(b)}\nRelis ces lignes, et tranche.", RAPPORT)
        return a | {"heure": heure(a, journal)}
    rapports = en_parallele(deux, journaux)
    resume = "\n".join(f"- {s} : cause = {r['cause']}, heure = {r['heure'] or 'inconnue'}" for s, r in rapports.items())
    return {"services": rapports, "premiere": c.structure(f"Rapports de vos lecteurs :\n{resume}\n\n{QUESTION}", PREMIERE)["premiere"]}


if __name__ == "__main__":
    noms = sys.argv[1].split(",") if len(sys.argv) > 1 else ["un_appel", "agent", "equipe", "equipe_muette", "debat"]
    for nom in noms:
        total, premieres, temps, c, fautes = 0, 0, 0.0, Compteur(), collections.Counter()
        passages = int(sys.argv[2]) if len(sys.argv) > 2 else 1
        for n, nuit in enumerate(NUITS * passages):
            debut = time.perf_counter()
            r = globals()[nom](c, nuit["journaux"])
            temps += time.perf_counter() - debut
            rendues = {s: (r["services"].get(s) or {}).get("cause") for s in SERVICES}
            justes = [s for s in SERVICES if rendues[s] == nuit["verite"][s]["cause"]]
            fautes.update(f"{nuit['verite'][s]['cause']}→{rendues[s]}" for s in SERVICES if s not in justes)
            total, premieres = total + len(justes), premieres + (r["premiere"] == nuit["premiere"])
            if "RELEVE" in os.environ:
                with open(os.environ["RELEVE"], "a", encoding="utf-8") as f:
                    f.write(json.dumps({"organisation": nom, "nuit": n % 4, "bilan": r}, ensure_ascii=False) + "\n")
        n = len(NUITS) * passages
        print(f"{nom:<14} causes {total:>2}/{6 * n}  première {premieres}/{n}  appels {c.appels / n:>4.1f}  jetons {(c.lus + c.ecrits) / n:>6.0f}  {temps / n:>5.1f} s  {dict(fautes)}", flush=True)
