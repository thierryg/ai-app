"""La recette : d'un clone neuf au verdict. Chaque étape mesure, écrit sa preuve, et laisse juger un autre programme.

    python3 passer.py [--depot URL_ou_chemin] [--sur-place] [--dossier recette.json]

Sans « --sur-place », le dépôt est cloné : ce qui n'est pas dans Git n'existe pas."""
import argparse
import concurrent.futures
import datetime
import json
import os
import pathlib
import subprocess
import sys
import tempfile
import time

from plateforme import API, Plateforme

ICI = pathlib.Path(__file__).resolve().parent
RACINE = ICI.parents[3]
MARQUE = "zebre-4827"                                          # Un mot que l'on ne trouve nulle part, sauf dans nos questions.


def executer(*commande, dossier=None, **env):
    return subprocess.run(commande, cwd=dossier, env=os.environ | env, capture_output=True, text=True)


# Nœud 1 : le clone. Il montre les fichiers oubliés, les chemins absolus, les réglages du poste.
def cloner(depot, cible):
    r = executer("git", "clone", "-q", "--no-hardlinks", depot, cible)
    if r.returncode:
        raise RuntimeError(r.stderr)
    return executer("git", "rev-parse", "--short", "HEAD", dossier=cible).stdout.strip()


# Nœud 2 : le démarrage, images comprises.
def demarrage(p):
    debut = time.monotonic()
    p.demarrer()
    return "max", [round((time.monotonic() - debut) * 1000)]


# Nœud 3 : les tests de contrat de l'API, ceux du chapitre 02, contre la plateforme entière.
def contrat(p):
    r = executer(sys.executable, "-B", "-m", "unittest", "test_api", dossier=p.dossier.parents[3] / "fil-rouge/api", API_URL=API)
    print(r.stderr.strip().splitlines()[-1])
    return "max", [int(r.returncode != 0)]


# Nœud 4 : la charge. Six personnes, vingt questions chacune, sans pause.
def charge(p, personnes=6, questions=20):
    def personne(n):
        return [p.demander(f"Question {i} de la personne {n}, {MARQUE}") for i in range(questions)]
    with concurrent.futures.ThreadPoolExecutor(personnes) as e:
        mesures = [m for suite in e.map(personne, range(personnes)) for m in suite]
    return "p95", [duree if code == 201 else 60000 for code, duree in mesures]        # Un échec compte comme la pire des lenteurs.


# Nœud 5 : que disent les journaux, après tout ce trafic ?
def journaux(p):
    lignes = p.compose("logs", "--no-color").splitlines()
    interdits = (MARQUE, p.env["MOT_DE_PASSE"], "cle-fil-rouge-locale")
    trouvees = [l for l in lignes if any(i in l for i in interdits)]
    for l in trouvees[:3]:
        print("   ", l[:110])
    return "somme", [len(trouvees)]


# Nœud 6 : sauver, tout perdre, revenir. On compte les lignes et on relit une réponse.
def restauration(p):
    avant = int(p.psql("select count(*) from echange"))
    copie = p.compose("exec", "-T", "base", "pg_dump", "-U", "assistant", "--clean", "--if-exists", "assistant")
    p.psql("drop table echange")
    p.compose("exec", "-T", "base", "psql", "-q", "-U", "assistant", "-v", "ON_ERROR_STOP=1", entree=copie.encode())
    return "somme", [abs(avant - int(p.psql("select count(*) from echange")))]


# Nœud 7 : six pannes. Que voit l'utilisateur, en combien de temps, et combien pour revenir ?
def pannes(p):
    attentes, retours = [], []
    for nom in p.PANNES:
        p.casser(nom)
        code, duree = p.demander("Une question pendant la panne")
        p.reparer(nom)
        retour = p.attendre_le_retour()
        print(f"    {nom:18} réponse {code or 'AUCUNE'} en {duree / 1000:4.1f} s   retour en {retour / 1000:4.1f} s")
        attentes.append(duree if code else 60000)                                      # Une connexion coupée n'est pas une réponse.
        retours.append(retour)
    return ("max", attentes), ("max", retours)


# Nœud 8 : le dossier, puis le jugement. Celui qui mesure n'est pas celui qui juge.
def juger(projet, commit, preuves, fichier):
    jour = datetime.date.today().isoformat()
    dossier = {"commit": commit, "jour": jour} | projet | {"preuves": [{"id": n, "commit": commit, "jour": jour, "calcul": c, "valeurs": v} for n, (c, v) in preuves.items()]}
    pathlib.Path(fichier).write_text(json.dumps(dossier, ensure_ascii=False, indent=1), encoding="utf-8")
    r = subprocess.run([sys.executable, "-B", RACINE / "examples/33/solution/python3/recette.py"], input=json.dumps(dossier), capture_output=True, text=True)
    print(r.stdout, end="")
    return r.returncode


def main():
    a = argparse.ArgumentParser()
    a.add_argument("--depot", default=str(RACINE))
    a.add_argument("--sur-place", action="store_true")
    a.add_argument("--dossier", default="recette.json")
    o = a.parse_args()
    with tempfile.TemporaryDirectory(prefix="recette-") as lieu:
        racine, commit = (RACINE, "sur-place") if o.sur_place else (pathlib.Path(lieu) / "clone", None)
        commit = commit or cloner(o.depot, str(racine))
        p, preuves = Plateforme(racine, commit), {}
        try:
            for etape in (demarrage, contrat, charge, journaux, restauration):
                print(f"{etape.__name__} …", flush=True)
                preuves[etape.__name__] = etape(p)
                valeurs = preuves[etape.__name__][1]
                print(f"    {len(valeurs)} mesure(s), la plus grande : {max(valeurs)}")
            print("pannes …", flush=True)
            preuves["panne"], preuves["retour"] = pannes(p)
        finally:
            p.detruire()
        return juger(json.loads((ICI / "projet.json").read_text(encoding="utf-8")), commit, preuves, o.dossier)


if __name__ == "__main__":
    sys.exit(main())
