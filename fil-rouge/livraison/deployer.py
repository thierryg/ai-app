"""Déploiement progressif de l'API, avec mesure et retour arrière automatique.

    deployer.py essayer  IMAGE@EMPREINTE   démarre l'image avec une base neuve et lance les tests de contrat
    deployer.py deployer IMAGE@EMPREINTE   10 %, 50 % puis 100 % du trafic, ou retour arrière
    deployer.py revenir                    redonne tout le trafic à la version précédente
    deployer.py etat                       affiche la version servie
"""
import json
import os
import re
import secrets
import subprocess
import sys
import time
import urllib.error
import urllib.request
from concurrent.futures import ThreadPoolExecutor

RESEAU, AIGUILLAGE = "production", "aiguillage"
PRODUCTION = os.environ.get("PRODUCTION_URL", "http://10.214.3.3:8080")
PALIERS = (10, 50, 100)
REQUETES = int(os.environ.get("REQUETES", "200"))   # Par palier.
ERREURS_MAX = 0.01                                  # 1 % de réponses en échec.
LENTEUR_MAX = 1.5                                   # p95 de la candidate / p95 de la version en place.
POSTGRES, NGINX = "postgres:18.7-alpine3.24", "nginx:1.30.9-alpine3.24"


def docker(*arguments, entree=None, tolerer=False):
    r = subprocess.run(["docker", *arguments], input=entree, capture_output=True, text=True)
    if r.returncode and not tolerer:
        raise SystemExit(f"docker {arguments[0]} a échoué : {r.stderr.strip()}")
    return r.stdout.strip()


def attendre(conteneur, commande, essais=60):
    for _ in range(essais):
        if subprocess.run(["docker", "exec", conteneur, *commande], capture_output=True).returncode == 0:
            return
        time.sleep(0.5)
    raise SystemExit(f"{conteneur} n'est pas prêt :\n{docker('logs', '--tail', '15', conteneur, tolerer=True)}")


def base(nom, reseau, mot_de_passe, *options):
    docker("run", "-d", "--name", nom, "--network", reseau, *options, "-e", "POSTGRES_USER=assistant",
           "-e", f"POSTGRES_PASSWORD={mot_de_passe}", POSTGRES)
    attendre(nom, ["pg_isready", "-h", "127.0.0.1", "-U", "assistant"])


def modele(nom, reseau, latence):
    """Modèle factice. En production il répond en 300 ms, comme un vrai service distant."""
    docker("create", "--name", nom, "--network", reseau, "--network-alias", "modele", "--restart", "unless-stopped",
           "python:3.14.11-slim-trixie", "python3", "-u", "/faux_llm.py",
           "--hote", "0.0.0.0", "--port", "8099", "--latence", str(latence))
    docker("cp", "faux_llm.py", f"{nom}:/faux_llm.py")
    docker("start", nom)


def api(nom, reseau, image, base_de_donnees, mot_de_passe):
    docker("run", "-d", "--name", nom, "--network", reseau, "--restart", "unless-stopped", "--read-only", "--cap-drop", "ALL",
           "--label", f"image={image}", "-e", "LLM_BASE_URL=http://modele:8099/v1",
           "-e", f"DATABASE_URL=postgresql://assistant:{mot_de_passe}@{base_de_donnees}/assistant", image)
    attendre(nom, ["python3", "-c", "import urllib.request as u; u.urlopen('http://127.0.0.1:8000/sante', timeout=2)"])


# --- Essai de l'image, dans un environnement jetable -------------------------------------------

def essayer(image):
    essai = "essai-" + secrets.token_hex(4)
    mot_de_passe = secrets.token_hex(12)
    conteneurs = [f"{essai}-{role}" for role in ("base", "modele", "api")]
    docker("network", "create", essai)
    try:
        base(conteneurs[0], essai, mot_de_passe, "--tmpfs", "/var/lib/postgresql")  # En mémoire : jetable et rapide.
        modele(conteneurs[1], essai, 0)
        api(conteneurs[2], essai, image, conteneurs[0], mot_de_passe)
        docker("network", "connect", essai, os.environ["HOSTNAME"])  # La tâche rejoint le réseau de l'essai.
        env = {**os.environ, "API_URL": f"http://{conteneurs[2]}:8000"}
        return subprocess.run([sys.executable, "-m", "unittest", "test_api"], env=env).returncode
    finally:
        docker("rm", "-fv", *conteneurs, tolerer=True)
        docker("network", "disconnect", "-f", essai, os.environ["HOSTNAME"], tolerer=True)
        docker("network", "rm", essai, tolerer=True)


# --- Production ----------------------------------------------------------------------------------

def configuration(active, candidate=None, part=0):
    """Configuration de l'aiguillage. La première ligne garde l'état : aucune autre mémoire n'est nécessaire."""
    regle = f"{part}% {candidate}; * {active};" if candidate and part < 100 else f"* {candidate or active};"
    return f"""# active={active} candidate={candidate or '-'} part={part}
split_clients "$request_id" $version {{ {regle} }}
server {{
    listen 8080;
    resolver 127.0.0.11 valid=1s ipv6=off;  # Sans IPv6, chercher ces adresses coûte des secondes.
    location / {{
        proxy_pass http://assistant-$version:8000;
        proxy_connect_timeout 2s;
        add_header X-Version $version always;
    }}
}}
"""


def aiguiller(*arguments):
    docker("exec", "-i", AIGUILLAGE, "sh", "-c", "cat > /etc/nginx/conf.d/default.conf && nginx -t && nginx -s reload",
           entree=configuration(*arguments))
    time.sleep(1)  # Les anciens processus de nginx terminent leurs requêtes.


def version_active():
    texte = docker("exec", AIGUILLAGE, "cat", "/etc/nginx/conf.d/default.conf", tolerer=True)
    trouve = re.match(r"# active=(\w+)", texte)
    return trouve and trouve[1]


def appeler(_):
    requete = urllib.request.Request(PRODUCTION + "/v1/questions", json.dumps({"question": "État du service ?"}).encode(),
                                     {"Idempotency-Key": "sonde-" + secrets.token_hex(12), "Content-Type": "application/json"})
    debut = time.monotonic()
    try:
        with urllib.request.urlopen(requete, timeout=10) as r:
            version, code = r.headers["X-Version"], r.status
            r.read()
    except urllib.error.HTTPError as erreur:
        version, code = erreur.headers["X-Version"], erreur.code
    except OSError:
        version, code = None, 0
    return version, code == 201, time.monotonic() - debut


def mesurer(nombre):
    """Envoie des requêtes et range les résultats par version : {version: (nombre, taux d'erreur, p95)}."""
    with ThreadPoolExecutor(8) as groupe:
        resultats = list(groupe.map(appeler, range(nombre)))
    mesures = {}
    for version in {r[0] for r in resultats}:
        siens = [r for r in resultats if r[0] == version]
        durees = sorted(r[2] for r in siens)
        mesures[version] = (len(siens), sum(not r[1] for r in siens) / len(siens), durees[int(0.95 * (len(durees) - 1))])
    return mesures


def afficher(titre, mesures):
    for version, (nombre, erreurs, p95) in sorted(mesures.items(), key=str):
        print(f"  {titre:<13}{version}  {nombre:>3} requêtes  {erreurs:>6.1%} d'erreurs  p95 {p95 * 1000:.0f} ms", flush=True)


def verdict(mesures, active, candidate, reference):
    """Renvoie None si la candidate est saine, sinon la raison du refus."""
    if None in mesures:
        return f"{mesures[None][0]} requête(s) sans aucune réponse"
    if candidate not in mesures:
        return "la candidate n'a reçu aucune requête : rien ne prouve qu'elle fonctionne"
    _, erreurs, p95 = mesures[candidate]
    if erreurs > ERREURS_MAX:
        return f"{erreurs:.1%} d'erreurs, pour {ERREURS_MAX:.0%} admis"
    if p95 > reference * LENTEUR_MAX:
        return f"p95 de {p95 * 1000:.0f} ms, pour {reference * LENTEUR_MAX * 1000:.0f} ms admis"
    return None


def deployer(image):
    mot_de_passe = os.environ["BASE_MOT_DE_PASSE"]
    active = version_active()
    if not active:
        print("Première installation : base, modèle, API et aiguillage.", flush=True)
        docker("network", "create", RESEAU, tolerer=True)
        docker("rm", "-f", "assistant-bleu", "modele-production", AIGUILLAGE, tolerer=True)
        if not docker("ps", "-aq", "--filter", "name=^base-production$"):
            base("base-production", RESEAU, mot_de_passe, "--restart", "unless-stopped",
                 "-v", "base-production:/var/lib/postgresql")
        modele("modele-production", RESEAU, 300)
        api("assistant-bleu", RESEAU, image, "base-production", mot_de_passe)
        docker("run", "-d", "--name", AIGUILLAGE, "--network", RESEAU, "--restart", "unless-stopped", "-p", "8080:8080", NGINX)
        aiguiller("bleu")
        mesures = mesurer(REQUETES)
        afficher("en place", mesures)
        return int("bleu" not in mesures or mesures["bleu"][1] > ERREURS_MAX)

    candidate = {"bleu": "vert", "vert": "bleu"}[active]
    docker("rm", "-f", f"assistant-{candidate}", tolerer=True)
    api(f"assistant-{candidate}", RESEAU, image, "base-production", mot_de_passe)
    _, erreurs, reference = mesurer(REQUETES).get(active, (0, 1.0, 0))
    if erreurs > ERREURS_MAX:
        print(f"AUCUN DÉPLOIEMENT : la version en place, {active}, échoue déjà ({erreurs:.1%}). La candidate n'y est pour rien.")
        return 1
    print(f"En place : {active}, p95 {reference * 1000:.0f} ms. Candidate : {candidate}.", flush=True)
    for part in PALIERS:
        aiguiller(active, candidate, part)
        mesures = mesurer(REQUETES)
        afficher(f"palier {part} %", mesures)
        raison = verdict(mesures, active, candidate, reference)
        if raison:
            aiguiller(active)
            print(f"RETOUR ARRIÈRE au palier {part} % : {raison}. Tout le trafic revient à {active}.")
            return 1
    aiguiller(candidate)
    print(f"{candidate} est en place. {active} reste démarrée pour un retour immédiat.")
    return 0


def revenir():
    active = version_active()
    autre = {"bleu": "vert", "vert": "bleu"}[active]
    attendre(f"assistant-{autre}", ["true"], essais=1)
    aiguiller(autre)
    print(f"Tout le trafic passe de {active} à {autre}.")
    return 0


def etat():
    active = version_active()
    print(active, docker("inspect", "--format", '{{index .Config.Labels "image"}}', f"assistant-{active}"))
    return 0


if __name__ == "__main__":
    actions = {"essayer": essayer, "deployer": deployer, "revenir": revenir, "etat": etat}
    if len(sys.argv) < 2 or sys.argv[1] not in actions:
        sys.exit(__doc__)
    sys.exit(actions[sys.argv[1]](*sys.argv[2:]))
