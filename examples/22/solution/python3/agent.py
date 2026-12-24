"""Un petit agent instrumenté : chaque réponse connaît sa trace et son coût. La télémétrie aide, elle ne gêne jamais."""
import json
import os
import re
import secrets
import sys
import time
import urllib.error
import urllib.parse
import urllib.request

ENV = os.environ
LLM, MODELE, OUTILS = ENV["LLM_BASE_URL"], ENV.get("LLM_MODEL") or "faux-llm-1", ENV["OUTILS_URL"]
FOURNISSEUR, AGENT = ENV.get("LLM_PROVIDER") or "local", "exploitation"
COLLECTEUR = ENV.get("OTEL_EXPORTER_OTLP_ENDPOINT", "").rstrip("/")
SERVICE, INSTANCE = ENV.get("OTEL_SERVICE_NAME") or "agent", secrets.token_hex(8)   # Deux agents du même nom ne mélangent pas leurs compteurs.
CONTENU = ENV.get("OTEL_INSTRUMENTATION_GENAI_CAPTURE_CONTENT") == "SPAN_ONLY"      # Toute autre valeur : aucun contenu.
PRIX = [float(p) for p in (ENV.get("PRIX") or "0,0,0").split(",")]                    # Entrée, cache, sortie, par million de jetons.
ECHANTILLON, LENT_S = float(ENV.get("ECHANTILLON") or 1), float(ENV.get("LENT_S") or 30)
TOURS, FILE_MAX = int(ENV.get("TOURS") or 12), int(ENV.get("FILE_MAX") or 512)
DUREES = [0.01 * 2**n for n in range(14)]                                             # Bornes conseillées par OpenTelemetry.
INTERNE, CLIENT = 1, 3
MASQUES = [(re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9-]+(\.[A-Za-z0-9-]+)+"), "[courriel]"),
           (re.compile(r"(?<![0-9])(\+33 ?|0)[1-9]([ .-]?[0-9]{2}){4}(?![0-9])"), "[telephone]")]


# ---- Les données, au format OTLP ----

def masquer(texte):
    for motif, remplacement in MASQUES:
        texte = motif.sub(remplacement, texte)
    return texte


def valeur(x):
    """Une valeur JSON devient une « AnyValue ». Les entiers voyagent en texte : JSON les arrondirait au-delà de 2^53."""
    if isinstance(x, bool):
        return {"boolValue": x}
    if isinstance(x, int):
        return {"intValue": str(x)}
    if isinstance(x, float):
        return {"doubleValue": x}
    if isinstance(x, str):
        return {"stringValue": x}
    if isinstance(x, list):
        return {"arrayValue": {"values": [valeur(v) for v in x]}}
    return {"kvlistValue": {"values": attributs(x)}} if isinstance(x, dict) else {}


def attributs(paires):
    return [{"key": k, "value": valeur(v)} for k, v in paires.items() if v is not None]


def sans_donnees_personnelles(x):
    if isinstance(x, str):
        return masquer(x)
    if isinstance(x, list):
        return [sans_donnees_personnelles(v) for v in x]
    return {k: sans_donnees_personnelles(v) for k, v in x.items()} if isinstance(x, dict) else x


class Span:
    def __init__(self, nom, genre, trace, parent="", **initiaux):
        self.nom, self.genre, self.trace, self.parent, self.attributs = nom, genre, trace, parent, {k.replace("__", "."): v for k, v in initiaux.items()}
        self.id, self.debut, self.chrono, self.fin, self.erreur = secrets.token_hex(8), time.time_ns(), time.monotonic(), 0, None

    def finir(self, erreur=None):
        self.duree = time.monotonic() - self.chrono                 # L'horloge murale peut reculer, pas celle-ci.
        self.fin, self.erreur = self.debut + int(self.duree * 1e9), erreur
        if erreur:
            self.attributs["error.type"] = erreur
        return self.duree

    @property
    def traceparent(self):
        return f"00-{self.trace}-{self.id}-01"

    def otlp(self):
        return {"traceId": self.trace, "spanId": self.id, **({"parentSpanId": self.parent} if self.parent else {}), "name": self.nom, "kind": self.genre,
                "startTimeUnixNano": str(self.debut), "endTimeUnixNano": str(self.fin), "attributes": attributs(self.attributs),
                "status": {"code": 2} if self.erreur else {}}


class Telemetrie:
    """Accumule, puis envoie après chaque mission. Un collecteur absent coûte deux secondes au plus, jamais une mission."""

    def __init__(self):
        self.debut, self.spans, self.journaux, self.perdus = time.time_ns(), [], [], 0
        self.compteurs, self.histogrammes = {}, {}

    def compter(self, nom, unite, quantite, **etiquettes):
        cle = nom, unite, tuple(sorted(etiquettes.items()))
        self.compteurs[cle] = self.compteurs.get(cle, 0) + quantite

    def mesurer(self, nom, secondes, **etiquettes):
        cases = self.histogrammes.setdefault((nom, "s", tuple(sorted(etiquettes.items()))), [[0] * (len(DUREES) + 1), 0.0])
        cases[0][sum(secondes > borne for borne in DUREES)] += 1    # Une borne appartient à la case de gauche.
        cases[1] += secondes

    def garder(self, spans, journal):
        self.spans += spans
        self.journaux = [*self.journaux, journal][-FILE_MAX:]
        trop = len(self.spans) - FILE_MAX
        if trop > 0:                                                # Mémoire bornée : on perd les plus anciens, et on le dit.
            self.perdus += trop
            del self.spans[:trop]

    def metriques(self):
        dates = {"startTimeUnixNano": str(self.debut), "timeUnixNano": str(time.time_ns())}
        etiquettes = lambda cle: attributs({k.replace("__", "."): v for k, v in cle[2]})
        sorties = {}
        for cle, total in self.compteurs.items():
            m = sorties.setdefault(cle[0], {"name": cle[0], "unit": cle[1], "sum": {"aggregationTemporality": 2, "isMonotonic": True, "dataPoints": []}})
            nombre = {"asInt": str(total)} if isinstance(total, int) else {"asDouble": total}
            m["sum"]["dataPoints"].append({**dates, **nombre, "attributes": etiquettes(cle)})
        for cle, (cases, somme) in self.histogrammes.items():
            m = sorties.setdefault(cle[0], {"name": cle[0], "unit": cle[1], "histogram": {"aggregationTemporality": 2, "dataPoints": []}})
            m["histogram"]["dataPoints"].append({**dates, "count": str(sum(cases)), "sum": somme, "bucketCounts": [str(c) for c in cases],
                                                 "explicitBounds": DUREES, "attributes": etiquettes(cle)})
        return list(sorties.values())

    def envoyer(self):
        if not COLLECTEUR:
            return
        enveloppe = lambda ressource, portee, nom, contenu: {ressource: [{"resource": {"attributes": attributs({"service.name": SERVICE, "service.instance.id": INSTANCE})},
                                                                          portee: [{"scope": {"name": "cursus.agent"}, nom: contenu}]}]}
        try:
            if self.spans:
                poster(f"{COLLECTEUR}/v1/traces", enveloppe("resourceSpans", "scopeSpans", "spans", [s.otlp() for s in self.spans]), delai=2).close()
                self.spans = []
            poster(f"{COLLECTEUR}/v1/metrics", enveloppe("resourceMetrics", "scopeMetrics", "metrics", self.metriques()), delai=2).close()
            if self.journaux:
                poster(f"{COLLECTEUR}/v1/logs", enveloppe("resourceLogs", "scopeLogs", "logRecords", self.journaux), delai=2).close()
                self.journaux = []
        except OSError:
            pass                                                    # On garde ce qui reste, et on réessaie après la mission suivante.


# ---- L'agent, et ses trois sortes de spans ----

def poster(adresse, corps, delai=120, **entetes):
    requete = urllib.request.Request(adresse, None if corps is None else json.dumps(corps).encode(), {"Content-Type": "application/json", **entetes})
    return urllib.request.urlopen(requete, timeout=delai)


def sorte(erreur):
    """Peu de valeurs possibles : « error.type » devient une étiquette de métrique."""
    if isinstance(erreur, urllib.error.HTTPError):
        return str(erreur.code)
    if isinstance(erreur, TimeoutError) or isinstance(getattr(erreur, "reason", None), TimeoutError):
        return "timeout"
    return "connexion" if isinstance(erreur, OSError) else "reponse"


class Mission:
    def __init__(self, demande, regles, telemetrie):
        self.t, self.conversation, self.spans = telemetrie, demande.get("conversation"), []
        self.tours = self.entree = self.sortie = 0
        self.cout = 0.0
        recu = re.fullmatch(r"00-([0-9a-f]{32})-([0-9a-f]{16})-[0-9a-f]{2}", demande.get("traceparent") or "")
        if recu and (int(recu[1], 16) == 0 or int(recu[2], 16) == 0):
            recu = None
        self.racine = self.ouvrir(f"invoke_agent {AGENT}", INTERNE, recu[1] if recu else secrets.token_hex(16), recu[2] if recu else "",
                                  gen_ai__operation__name="invoke_agent", gen_ai__request__model=MODELE)
        self.tache, self.regles = demande["tache"], regles

    def ouvrir(self, nom, genre, trace=None, parent=None, **initiaux):
        span = Span(nom, genre, trace or self.racine.trace, self.racine.id if parent is None else parent, gen_ai__agent__name=AGENT,
                    gen_ai__conversation__id=self.conversation, **initiaux)
        self.spans.append(span)
        return span

    def discuter(self, messages, contrats):
        adresse = urllib.parse.urlsplit(LLM)
        span = self.ouvrir(f"chat {MODELE}", CLIENT, gen_ai__operation__name="chat", gen_ai__provider__name=FOURNISSEUR, gen_ai__request__model=MODELE,
                           gen_ai__request__stream=True, server__address=adresse.hostname, server__port=adresse.port or (443 if adresse.scheme == "https" else 80))
        commun = {"gen_ai__operation__name": "chat", "gen_ai__provider__name": FOURNISSEUR, "gen_ai__request__model": MODELE}
        self.tours += 1
        erreur, usage, fin, message, appels = None, {}, None, {"role": "assistant", "content": ""}, {}
        try:
            entetes = {"traceparent": span.traceparent} | ({"Authorization": f"Bearer {ENV['LLM_API_KEY']}"} if ENV.get("LLM_API_KEY") else {})
            corps = {"model": MODELE, "messages": messages, "tools": contrats, "temperature": 0, "max_tokens": 700,
                     "stream": True, "stream_options": {"include_usage": True}}
            with poster(f"{LLM}/chat/completions", corps, **entetes) as flux:
                for ligne in flux:
                    if not ligne.startswith(b"data:") or ligne[5:].strip() == b"[DONE]":
                        continue
                    morceau = json.loads(ligne[5:])
                    if "gen_ai.response.time_to_first_chunk" not in span.attributs:
                        premier = time.monotonic() - span.chrono
                        span.attributs["gen_ai.response.time_to_first_chunk"] = premier
                        self.t.mesurer("gen_ai.client.inference.time_to_first_chunk", premier, **commun)
                    span.attributs |= {"gen_ai.response.id": morceau.get("id"), "gen_ai.response.model": morceau.get("model")}
                    usage = morceau.get("usage") or usage
                    for choix in morceau.get("choices") or []:
                        fin = choix.get("finish_reason") or fin
                        delta = choix.get("delta") or {}
                        message["content"] += delta.get("content") or ""
                        for bout in delta.get("tool_calls") or []:
                            appel = appels.setdefault(bout["index"], {"id": "", "type": "function", "function": {"name": "", "arguments": ""}})
                            appel["id"] += bout.get("id") or ""
                            for champ in ("name", "arguments"):
                                appel["function"][champ] += (bout.get("function") or {}).get(champ) or ""
            if fin not in ("stop", "tool_calls"):
                raise ValueError(f"réponse incomplète : {fin}")
            if appels:
                message["tool_calls"] = [appels[n] for n in sorted(appels)]
            return message
        except (OSError, ValueError, KeyError, TypeError) as probleme:
            erreur = sorte(probleme)
            raise
        finally:                                                    # Même en panne, les jetons déjà payés sont comptés.
            entree, sortie = usage.get("prompt_tokens", 0), usage.get("completion_tokens", 0)
            cache = (usage.get("prompt_tokens_details") or {}).get("cached_tokens") or 0
            cout = ((entree - cache) * PRIX[0] + cache * PRIX[1] + sortie * PRIX[2]) / 1e6
            self.entree, self.sortie, self.cout = self.entree + entree, self.sortie + sortie, self.cout + cout
            if usage:
                span.attributs |= {"gen_ai.usage.input_tokens": entree, "gen_ai.usage.output_tokens": sortie, "cursus.cout": cout,
                                   "gen_ai.usage.cache_read.input_tokens": cache or None}
                for nom, quantite in (("input_tokens", entree), ("cache_read.input_tokens", cache), ("output_tokens", sortie)):
                    self.t.compter(f"gen_ai.client.inference.usage.{nom}", "{token}", quantite, **commun)
                self.t.compter("cursus.cout", "EUR", cout, gen_ai__agent__name=AGENT, gen_ai__request__model=MODELE)
            if fin:
                span.attributs["gen_ai.response.finish_reasons"] = [fin]
            self.t.mesurer("gen_ai.client.inference.duration", span.finir(erreur), **commun, **({"error__type": erreur} if erreur else {}))

    def agir(self, appel, connus):
        nom = appel["function"]["name"]
        etiquette = nom if nom in connus else "inconnu"             # Un nom inventé par le modèle ne crée pas une nouvelle série.
        span = self.ouvrir(f"execute_tool {etiquette}", INTERNE, gen_ai__operation__name="execute_tool", gen_ai__tool__name=etiquette,
                           gen_ai__tool__type="function", gen_ai__tool__call__id=appel["id"])
        erreur, resultat = None, None
        try:
            arguments = json.loads(appel["function"]["arguments"])
            if CONTENU:
                span.attributs["gen_ai.tool.call.arguments"] = sans_donnees_personnelles(arguments)
            if nom in connus:
                with poster(f"{OUTILS}/outils/{nom}", arguments, traceparent=span.traceparent) as r:
                    resultat = json.load(r)
            else:
                resultat = {"erreur": "outil inconnu"}
            erreur = "outil" if "erreur" in resultat else None
        except ValueError:
            erreur, resultat = "arguments", {"erreur": "les arguments ne sont pas du JSON"}
        except OSError as probleme:
            erreur = sorte(probleme)
            raise
        finally:
            if CONTENU and resultat is not None:
                span.attributs["gen_ai.tool.call.result"] = sans_donnees_personnelles(resultat)
            self.t.mesurer("gen_ai.execute_tool.duration", span.finir(erreur), gen_ai__tool__name=etiquette, **({"error__type": erreur} if erreur else {}))
        return json.dumps(resultat, ensure_ascii=False), erreur

    def conduire(self):
        with poster(f"{OUTILS}/outils", None, traceparent=self.racine.traceparent) as r:
            contrats = [{k: v for k, v in c.items() if k != "effet"} for c in json.load(r)]
        connus = {c["function"]["name"] for c in contrats}
        messages = [{"role": "system", "content": self.regles["consigne"]}, {"role": "user", "content": self.tache}]
        erreurs = muets = 0
        while self.tours < TOURS:
            message = self.discuter(messages, [*contrats, self.regles["terminer"]])
            messages.append(message)
            if not message.get("tool_calls"):
                muets += 1
                if muets == 3:
                    return "echec", "le modèle ne termine pas la mission"
                messages.append({"role": "user", "content": "Continue avec un outil, ou appelle « terminer »."})
                continue
            for appel in message["tool_calls"]:
                if appel["function"]["name"] == "terminer":
                    fin = json.loads(appel["function"]["arguments"])
                    return fin["issue"], fin["compte_rendu"]
                contenu, erreur = self.agir(appel, connus)
                erreurs = erreurs + 1 if erreur else 0
                if erreurs == 3:
                    return "echec", "3 erreurs d'outil de suite"
                messages.append({"role": "tool", "tool_call_id": appel["id"], "content": contenu})
        return "budget", f"{self.tours} tours"

    def traiter(self):
        try:
            etat, reponse = self.conduire()
        except (OSError, ValueError, KeyError, TypeError) as probleme:
            etat, reponse = "erreur", sorte(probleme)
        self.clore(etat, reponse)
        return {"etat": etat, "reponse": reponse, "tours": self.tours, "jetons": self.entree + self.sortie, "cout": round(self.cout, 6), "trace": self.racine.trace}

    def clore(self, etat, reponse):
        rate, racine = etat in ("echec", "budget", "erreur"), self.racine
        duree = racine.finir(etat if rate else None)
        racine.attributs |= {"gen_ai.usage.input_tokens": self.entree, "gen_ai.usage.output_tokens": self.sortie, "cursus.cout": self.cout,
                             "cursus.issue": etat, "cursus.tours": self.tours}
        if CONTENU:
            texte = lambda role, contenu, **plus: [{"role": role, "parts": [{"type": "text", "content": masquer(contenu)}], **plus}]
            racine.attributs |= {"gen_ai.input.messages": texte("user", self.tache), "gen_ai.output.messages": texte("assistant", reponse, finish_reason="stop")}
        self.t.mesurer("gen_ai.invoke_agent.duration", duree, gen_ai__operation__name="invoke_agent", gen_ai__agent__name=AGENT,
                       **({"error__type": etat} if rate else {}))
        # Le tri se fait à la fin, quand on sait : les échecs et les lenteurs restent toujours, le reste au tirage.
        gardee = rate or duree >= LENT_S or int(racine.trace[-8:], 16) / 2**32 < ECHANTILLON
        journal = {"timeUnixNano": str(racine.fin), "severityNumber": 13 if rate else 9, "severityText": "WARN" if rate else "INFO",
                   "traceId": racine.trace, "spanId": racine.id, "body": {"stringValue": "mission terminée"},
                   "attributes": attributs({"cursus.issue": etat, "cursus.tours": self.tours, "cursus.cout": self.cout, "cursus.trace_gardee": gardee})}
        self.t.garder(self.spans if gardee else [], journal)


if __name__ == "__main__":
    telemetrie = Telemetrie()
    consignes = json.load(open(sys.argv[1], encoding="utf-8"))
    for demande_recue in sys.stdin:
        print(json.dumps(Mission(json.loads(demande_recue), consignes, telemetrie).traiter(), ensure_ascii=False), flush=True)
        telemetrie.envoyer()                                        # Après la réponse : la personne n'attend pas nos mesures.
    if telemetrie.perdus:
        print(json.dumps({"spans_perdus": telemetrie.perdus}), file=sys.stderr)
