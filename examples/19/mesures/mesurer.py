"""Mesure une plateforme déjà démarrée : latence, débit, mémoire, taille, et ce que devient un document quand on la tue en plein travail.

ENTREE=… BUREAU=… [ENTETES=…] [ENVELOPPE=…] python3 mesurer.py ../workflows/n8n n8n
Le second argument et les suivants nomment les services à tuer. Le résultat est une ligne de JSON.
"""
import concurrent.futures
import json
import pathlib
import statistics
import subprocess
import sys
import threading
import time

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent / "tests"))
import test_documents as t  # noqa: E402

dossier, services = pathlib.Path(sys.argv[1]).resolve(), sys.argv[2:]
cas = t.Documents()
cas.setUpClass()


def compose(*mots):
    return subprocess.run(["docker", "compose", *mots], cwd=dossier, capture_output=True, text=True, check=True).stdout


def chrono(ident):
    debut = time.perf_counter()
    assert cas.envoyer(id=ident, texte=t.FACTURE)["etat"] == "classé"
    return 1000 * (time.perf_counter() - debut)


def memoire():
    lignes = subprocess.run(["docker", "stats", "--no-stream", "--format", "{{.Name}} {{.MemUsage}}", *compose("ps", "-q").split()], capture_output=True, text=True).stdout
    unite = {"KiB": 1 / 1024, "MiB": 1, "GiB": 1024}
    return round(sum(float(m[:-3]) * unite[m[-3:]] for n, m, *_ in (ligne.split() for ligne in lignes.splitlines()) if "bureau" not in n))


cas.preparer()
for i in range(5):
    chrono(f"chauffe-{i}")
temps = sorted(chrono(f"a-{i}") for i in range(50))
cas.preparer(lenteur=1)                                          # Un modèle qui met une seconde : la plateforme sait-elle attendre à plusieurs ?
debut = time.perf_counter()
with concurrent.futures.ThreadPoolExecutor(20) as p:
    list(p.map(chrono, (f"b-{i}" for i in range(20))))
vingt = time.perf_counter() - debut
occupee = memoire()

cas.preparer(lenteur=6)
recu = {}


def envoi():
    try:
        recu["reponse"] = cas.envoyer(id="coupe-1", texte=t.FACTURE)["etat"]
    except Exception as erreur:
        recu["reponse"] = type(erreur).__name__


fil = threading.Thread(target=envoi)
fil.start()
time.sleep(3)
compose("kill", *services)
debut = time.perf_counter()
fil.join()
compose("up", "-d")
for i in range(200):
    try:
        cas.envoyer(id=f"reveil-{i}", texte="Bonjour.")
        break
    except Exception:
        time.sleep(1)
retour = time.perf_counter() - debut
limite = time.time() + 90
while time.time() < limite and "coupe-1" not in [d["id"] for d in cas.etat()["dossiers"]]:
    time.sleep(2)
repris = "coupe-1" in [d["id"] for d in cas.etat()["dossiers"]]

images = {ligne.split()[0] for ligne in compose("config", "--images").splitlines() if "bureau" not in ligne}
taille = sum(int(subprocess.run(["docker", "image", "inspect", i, "--format", "{{.Size}}"], capture_output=True, text=True).stdout or 0) for i in images)
print(json.dumps({"plateforme": dossier.name, "p50_ms": round(statistics.median(temps)), "p95_ms": round(temps[47]), "vingt_a_la_fois_s": round(vingt, 1), "memoire_mio": occupee,
                  "images_mo": round(taille / 1e6), "client_au_moment_de_l_arret": recu["reponse"], "reprise_seule_en_90_s": repris, "retour_en_service_s": round(retour)}, ensure_ascii=False))
