"""Une trace par requête, un span par appel sortant. Ni le domaine ni les adaptateurs ne savent que ce fichier existe."""
import contextlib
import contextvars
import json
import queue
import re
import secrets
import sys
import threading
import time
import urllib.error
import urllib.parse
import urllib.request

COURANT = contextvars.ContextVar("span", default=None)
VALIDE = re.compile(r"00-(?!0{32})([0-9a-f]{32})-(?!0{16})([0-9a-f]{16})-[0-9a-f]{2}")
SERVEUR, CLIENT = 2, 3                                    # Les numéros d'OTLP pour la nature d'un span.


class Traceur:
    def __init__(self, collecteur, service="fil-rouge-api", file_max=1000):
        self.adresse, self.service = collecteur.rstrip("/") + "/v1/traces", service
        self.file, self.perdus = queue.Queue(file_max), 0
        self.direct = urllib.request.build_opener()       # Envoyer une trace ne doit pas créer une trace.
        threading.Thread(target=self._envoyer, daemon=True).start()

    @contextlib.contextmanager
    def span(self, nom, nature, traceparent=None, **attributs):
        venu = VALIDE.fullmatch(traceparent or "")
        parent = COURANT.get() or (venu and {"traceId": venu[1], "spanId": venu[2]})
        s = {"traceId": parent["traceId"] if parent else secrets.token_hex(16), "spanId": secrets.token_hex(8), "name": nom, "kind": nature,
             "startTimeUnixNano": str(time.time_ns()), "a": attributs, **({"parentSpanId": parent["spanId"]} if parent else {})}
        jeton = COURANT.set(s)
        try:
            yield s
        except Exception as erreur:
            s["a"]["error.type"] = type(erreur).__name__
            raise
        finally:
            COURANT.reset(jeton)
            self.finir(s)

    def finir(self, s):
        s["endTimeUnixNano"] = str(time.time_ns())
        a = s.pop("a")
        s["attributes"] = [{"key": k, "value": {"intValue": str(v)} if isinstance(v, int) else {"stringValue": v}} for k, v in a.items()]
        if "error.type" in a:
            s["status"] = {"code": 2}
        try:
            self.file.put_nowait(s)                       # File pleine : on perd une trace, jamais une réponse.
        except queue.Full:
            self.perdus += 1

    def _envoyer(self):
        while True:
            lot = [self.file.get()]
            time.sleep(0.5)
            while len(lot) < 200 and not self.file.empty():
                lot.append(self.file.get())
            corps = {"resourceSpans": [{"resource": {"attributes": [{"key": "service.name", "value": {"stringValue": self.service}}]}, "scopeSpans": [{"scope": {"name": "fil-rouge"}, "spans": lot}]}]}
            try:
                self.direct.open(urllib.request.Request(self.adresse, json.dumps(corps).encode(), {"Content-Type": "application/json"}), timeout=2).close()
            except OSError:
                self.perdus += len(lot)
                print(json.dumps({"evenement": "traces perdues", "nombre": self.perdus}), file=sys.stderr, flush=True)

    # ---- Les appels sortants : tous passent par urllib, il suffit de se placer là ----
    def open(self, requete, data=None, timeout=30):
        if COURANT.get() is None:
            return self.direct.open(requete, data, timeout)
        requete = requete if isinstance(requete, urllib.request.Request) else urllib.request.Request(requete)
        url = urllib.parse.urlsplit(requete.full_url)
        # Le chemin seul : une adresse complète peut contenir une question ou un secret.
        with self.span(f"{requete.get_method()} {url.path}", CLIENT, **{"server.address": url.hostname, "http.request.method": requete.get_method()}) as s:
            requete.add_header("traceparent", f"00-{s['traceId']}-{s['spanId']}-01")
            reponse = self.direct.open(requete, data, timeout)
            s["a"]["http.response.status_code"] = reponse.status
            return reponse


def tracer(classe, traceur):
    """Rend la même classe HTTP, observée. L'en-tête X-Trace-Id permet au support de retrouver une réponse."""
    class Observee(classe):
        def send_response(self, code, message=None):
            super().send_response(code, message)
            if s := COURANT.get():
                s["a"]["http.response.status_code"] = code
                if code >= 500:
                    s["a"]["error.type"] = str(code)
                self.send_header("X-Trace-Id", s["traceId"])

    def observer(methode):
        def recue(self):
            if self.path == "/sante":                     # Une sonde toutes les deux secondes noierait le reste.
                return methode(self)
            route = re.sub(r"(/v1/questions)/.+", r"\1/{id}", self.path.split("?")[0])
            with traceur.span(f"{self.command} {route}", SERVEUR, self.headers.get("traceparent"), **{"http.request.method": self.command, "http.route": route}):
                return methode(self)
        return recue

    for nom in ("do_GET", "do_POST", "do_DELETE"):
        setattr(Observee, nom, observer(getattr(classe, nom)))
    urllib.request.install_opener(traceur)
    return Observee
