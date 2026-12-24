"""Un agent borné, sans framework : une machine à états, un journal, et une fin que le programme vérifie."""
import collections
import json
import os
import sys
import time
import urllib.request

LLM, MODELE = os.environ["LLM_BASE_URL"], os.environ.get("LLM_MODEL") or "faux-llm-1"
OUTILS = os.environ["OUTILS_URL"]
REPETITIONS, ERREURS, REFUS = 3, 3, 2

REGLES = json.load(open(sys.argv[1], encoding="utf-8"))         # Consignes et schémas, communs aux sept langages.


class Arret(Exception):
    """La mission s'arrête. L'état dit pourquoi : budget, boucle, echec ou erreur."""

    def __init__(self, etat, raison):
        super().__init__(raison)
        self.etat = etat


def http(adresse, corps=None):
    entetes = {"Content-Type": "application/json"}
    if adresse.startswith(LLM) and (cle := os.environ.get("LLM_API_KEY")):
        entetes["Authorization"] = f"Bearer {cle}"
    donnees = None if corps is None else json.dumps(corps).encode()
    with urllib.request.urlopen(urllib.request.Request(adresse, donnees, entetes), timeout=120) as r:
        return json.load(r)


class Mission:
    def __init__(self, demande):
        self.tache, self.mode = demande["tache"], demande.get("mode", "react")
        self.budget = {"tours": 12, "jetons": 40000, "secondes": 120} | demande.get("budget", {})
        self.debut, self.tours, self.jetons = time.monotonic(), 0, 0
        self.journal, self.plan, self.vus = [], [], collections.Counter()
        self.changements = 0                                   # Réparations réussies depuis le début.
        self.a_verifier = {}                                   # service réparé → vrai si la réparation a réussi
        self.contrats = http(f"{OUTILS}/outils")
        self.effets = {c["function"]["name"] for c in self.contrats if c.pop("effet", False)}
        self.messages = [{"role": "system", "content": REGLES["consigne"]}, {"role": "user", "content": self.tache}]

    def noter(self, etat, **details):
        self.journal.append({"tour": self.tours, "etat": etat, **details})

    # ---- Le modèle, et le budget contrôlé avant chaque appel ----

    def appeler(self, messages, **options):
        if self.tours >= self.budget["tours"]:
            raise Arret("budget", f"{self.tours} tours")
        if self.jetons >= self.budget["jetons"]:
            raise Arret("budget", f"{self.jetons} jetons")
        if time.monotonic() - self.debut >= self.budget["secondes"]:
            raise Arret("budget", "durée dépassée")
        self.tours += 1
        reponse = http(f"{LLM}/chat/completions", {"model": MODELE, "messages": messages, "temperature": 0, "max_tokens": 700, **options})
        self.jetons += reponse.get("usage", {}).get("total_tokens", 0)
        choix = reponse["choices"][0]
        if choix["finish_reason"] not in ("stop", "tool_calls"):
            raise Arret("erreur", f"réponse incomplète ({choix['finish_reason']})")
        return choix["message"]

    def structurer(self, consigne, texte, schema):
        format_attendu = {"type": "json_schema", "json_schema": {"name": "reponse", "strict": True, "schema": schema}}
        message = self.appeler([{"role": "system", "content": consigne}, {"role": "user", "content": texte}], response_format=format_attendu)
        return json.loads(message["content"])

    # ---- Les états ----

    def planifier(self):
        outils = "\n".join(f"- {c['function']['name']} : {c['function']['description']}" for c in self.contrats)
        self.plan = self.structurer(REGLES["plan"], f"Outils :\n{outils}\n\nMission : {self.tache}", REGLES["schema_plan"])["etapes"]
        self.noter("planifier", etapes=len(self.plan))
        etapes = "\n".join(f"{n}. {e}" for n, e in enumerate(self.plan, 1))
        self.messages[1]["content"] += f"\n\nPlan proposé, à adapter selon ce que tu constates :\n{etapes}"

    def agir(self, appel):
        nom, texte = appel["function"]["name"], appel["function"]["arguments"]
        try:
            arguments = json.loads(texte)
            resultat = http(f"{OUTILS}/outils/{nom}", arguments) if nom in {c["function"]["name"] for c in self.contrats} else {
                "erreur": "outil inconnu", "conseil": "Utilisez un outil de la liste."}
        except ValueError:
            arguments, resultat = {}, {"erreur": "les arguments ne sont pas du JSON", "conseil": "Envoyez un objet.", "invalide": True}
        reussi = "erreur" not in resultat
        self.noter("agir", outil=nom, arguments=arguments, statut="ok" if reussi else "erreur")
        service = arguments.get("service") if isinstance(arguments, dict) else None
        if nom in self.effets and "invalide" not in resultat:  # Un appel refusé n'a rien touché.
            self.a_verifier[service] = reussi
            self.changements += reussi
        elif nom == "lire_etat" and reussi and resultat["resultat"]["etat"] == "en marche":
            self.a_verifier.pop(service, None)                 # Seule une lecture faite APRÈS la réparation la confirme.
        contenu = json.dumps(resultat, ensure_ascii=False)
        # Une lecture refaite après une réparation n'est pas une répétition : le monde a changé.
        cle = nom, texte, contenu, 0 if nom in self.effets else self.changements
        self.vus[cle] += 1
        if self.vus[cle] == REPETITIONS:
            raise Arret("boucle", f"{nom} répété {REPETITIONS} fois, avec le même résultat")
        return contenu

    def verifier(self, fin):
        """Le modèle dit avoir fini. Ce contrôle ne lui demande pas son avis : il relit le journal."""
        if fin.get("issue") not in ("resolu", "impossible", "information") or not fin.get("compte_rendu"):
            return "issue ou compte_rendu manquant"
        if fin["issue"] == "resolu" and self.a_verifier:
            noms = ", ".join(sorted(str(s) for s in self.a_verifier))
            return f"rien ne prouve que {noms} fonctionne : appelle lire_etat, puis répare ou termine avec « impossible »"
        return ""

    def critiquer(self, fin):
        lignes = "\n".join(json.dumps(l, ensure_ascii=False) for l in self.journal)
        texte = f"Demande : {self.tache}\n\nJournal :\n{lignes}\n\nCompte rendu : {json.dumps(fin, ensure_ascii=False)}"
        avis = self.structurer(REGLES["critique"], texte, REGLES["schema_critique"])
        self.noter("critiquer", statut="accepte" if avis["accepte"] else "refuse")
        return "" if avis["accepte"] else avis["manque"] or "travail refusé par la relecture"

    # ---- La boucle ----

    def conduire(self):
        if self.mode == "plan":
            self.planifier()
        refus, critiques, erreurs = 0, 0, 0
        while True:
            message = self.appeler(self.messages, tools=[*self.contrats, REGLES["terminer"]])
            appels = message.get("tool_calls") or []
            self.messages.append(message)
            if not appels:                                      # Du texte sans outil : ce n'est pas une fin.
                refus += 1
                self.noter("refuser", raison="aucun outil appelé")
                if refus > REFUS:
                    raise Arret("echec", "le modèle ne termine pas la mission")
                self.messages.append({"role": "user", "content": "Continue avec un outil, ou appelle « terminer »."})
                continue
            fin = None
            for appel in appels:
                if appel["function"]["name"] != "terminer":
                    contenu = self.agir(appel)
                    erreurs = erreurs + 1 if '"erreur"' in contenu[:12] else 0
                    if erreurs == ERREURS:
                        raise Arret("echec", f"{ERREURS} erreurs d'outil de suite")
                else:
                    try:
                        fin = json.loads(appel["function"]["arguments"])
                    except ValueError:
                        fin = {}
                    manque = self.verifier(fin)
                    if not manque and self.mode == "critique" and critiques == 0:
                        critiques, manque = 1, self.critiquer(fin)
                    if not manque:
                        self.noter("terminer", statut=fin["issue"])
                        return fin
                    refus += 1
                    self.noter("refuser", raison=manque)
                    if refus > REFUS:
                        raise Arret("echec", "fin refusée : " + manque)
                    contenu = json.dumps({"erreur": "mission non terminée", "conseil": manque}, ensure_ascii=False)
                self.messages.append({"role": "tool", "tool_call_id": appel["id"], "content": contenu})


def traiter(demande):
    mission = None
    try:
        mission = Mission(demande)
        fin = mission.conduire()
        etat, texte = fin["issue"], fin["compte_rendu"]
    except Arret as arret:
        etat, texte = arret.etat, str(arret)
    except (OSError, ValueError, KeyError, IndexError, TypeError) as erreur:
        etat, texte = "erreur", type(erreur).__name__
    m = mission
    return {"etat": etat, "reponse": texte, "tours": m.tours if m else 0, "jetons": m.jetons if m else 0,
            "plan": m.plan if m else [], "journal": m.journal if m else []}


if __name__ == "__main__":
    for ligne in sys.stdin:
        print(json.dumps(traiter(json.loads(ligne)), ensure_ascii=False), flush=True)
