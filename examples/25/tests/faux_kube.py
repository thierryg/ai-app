"""Un minuscule serveur d'API Kubernetes : trois sortes d'objets, l'« apply » côté serveur, et les pannes que l'on demande."""
import copy
import http.server
import json
import re
import threading
import urllib.parse
import uuid

SORTES = {"configmaps": "ConfigMap", "services": "Service", "deployments": "Deployment"}


def feuilles(o, chemin=()):
    if isinstance(o, dict) and o:
        for k, v in o.items():
            yield from feuilles(v, (*chemin, k))
    else:
        yield chemin


def fusionner(cible, source):
    for k, v in source.items():
        if isinstance(v, dict) and isinstance(cible.get(k), dict):
            fusionner(cible[k], v)
        else:
            cible[k] = copy.deepcopy(v)


def retirer(o, chemin):
    for k in chemin[:-1]:
        o = o.get(k)
        if not isinstance(o, dict):
            return
    o.pop(chemin[-1], None)


class Kube:
    def __init__(self):
        self.objets, self.a_nous, self.appels = {}, {}, []       # (pluriel, nom) -> objet, champs demandés par « cursus »
        self.pannes = {}                                         # (méthode, nom) -> code HTTP
        self.verrou = threading.Lock()
        autre = self

        class G(http.server.BaseHTTPRequestHandler):
            protocol_version = "HTTP/1.1"

            def log_message(self, *_):
                pass

            def traiter(self):
                taille = int(self.headers.get("Content-Length") or 0)
                corps = json.loads(self.rfile.read(taille)) if taille else None
                with autre.verrou:
                    code, objet = autre.repondre(self.command, self.path, self.headers.get("Content-Type", ""), corps)
                octets = json.dumps(objet).encode()
                self.send_response(code)
                self.send_header("Content-Type", "application/json")
                self.send_header("Content-Length", str(len(octets)))
                self.end_headers()
                self.wfile.write(octets)
            do_GET = do_PATCH = do_DELETE = do_POST = do_PUT = traiter

        class Serveur(http.server.ThreadingHTTPServer):
            def handle_error(self, *_):
                pass                                             # Un client parti sans dire au revoir : c'est son droit.
        self.http = Serveur(("127.0.0.1", 0), G)
        self.http.daemon_threads = True
        self.url = f"http://127.0.0.1:{self.http.server_port}"
        threading.Thread(target=self.http.serve_forever, args=(0.02,), daemon=True).start()

    def fermer(self):
        self.http.shutdown()
        self.http.server_close()

    def repondre(self, methode, cible, genre, corps):
        u = urllib.parse.urlsplit(cible)
        question = urllib.parse.parse_qs(u.query)
        m = re.fullmatch(r"/(api/v1|apis/apps/v1)/namespaces/essai/(\w+)(?:/([a-z0-9-]+))?", u.path)
        if not m or m[2] not in SORTES or (m[2] == "deployments") != (m[1] == "apis/apps/v1"):
            self.appels.append((methode, u.path))
            return 404, {"kind": "Status", "code": 404}
        pluriel, nom = m[2], m[3]
        self.appels.append((methode, f"{SORTES[pluriel]}/{nom or ''}"))
        if code := self.pannes.get((methode, nom)):
            return code, {"kind": "Status", "code": code, "message": "panne demandée"}
        cle = (pluriel, nom)
        if methode == "GET" and nom:
            return (200, self.objets[cle]) if cle in self.objets else (404, {"kind": "Status", "code": 404})
        if methode == "GET":
            k, _, v = question.get("labelSelector", [""])[0].partition("=")
            return 200, {"kind": "List", "items": [o for (p, _), o in sorted(self.objets.items()) if p == pluriel and (not k or (o["metadata"].get("labels") or {}).get(k) == v)]}
        if methode == "PATCH" and nom and genre.startswith("application/apply-patch+yaml") and question.get("fieldManager") and question.get("force") == ["true"]:
            if corps["metadata"]["name"] != nom:
                return 422, {"kind": "Status", "code": 422}
            return 200, self.appliquer(cle, corps)
        if methode == "DELETE" and nom:
            if cle not in self.objets:
                return 404, {"kind": "Status", "code": 404}
            if (corps or {}).get("preconditions", {}).get("uid") != self.objets[cle]["metadata"]["uid"]:
                return 409, {"kind": "Status", "code": 409}
            self.a_nous.pop(cle, None)
            return 200, self.objets.pop(cle)
        return 415, {"kind": "Status", "code": 415}

    def appliquer(self, cle, corps):
        o = self.objets.setdefault(cle, {"metadata": {"uid": uuid.uuid4().hex, "generation": 0}})
        avant = copy.deepcopy(o.get("spec"))
        for chemin in self.a_nous.get(cle, set()) - set(feuilles(corps)):
            retirer(o, chemin)
        self.a_nous[cle] = set(feuilles(corps))
        fusionner(o, corps)
        if cle[0] == "deployments":                              # Le vrai serveur remplit ce que l'on n'a pas dit.
            o["spec"].setdefault("replicas", 1)
            o["spec"].setdefault("revisionHistoryLimit", 10)
        if cle[0] == "services":
            o["spec"].setdefault("clusterIP", "10.43.0.7")
        if o.get("spec") != avant:
            o["metadata"]["generation"] += 1
        return o

    # --- Pour les tests
    def poser(self, pluriel, nom, objet):
        objet.setdefault("metadata", {}).update(name=nom)
        objet["metadata"].setdefault("uid", uuid.uuid4().hex)
        self.objets[pluriel, nom] = objet

    def deployer(self, nom, conditions=()):
        """Le contrôleur a fini son travail."""
        o = self.objets["deployments", nom]
        n = o["spec"]["replicas"]
        o["status"] = {"observedGeneration": o["metadata"]["generation"], "replicas": n, "updatedReplicas": n, "availableReplicas": n, "conditions": list(conditions)}
