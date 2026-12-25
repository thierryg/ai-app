"""Le registre : quel modèle, né de quoi, servi où, et qui l'a décidé.

    python3 registre.py enregistrer                       # dev, alias « candidat »
    python3 registre.py promouvoir preprod                # contrôle du contrat, par la machine
    python3 registre.py promouvoir prod --par alice       # comparaison avec le champion, et un nom
    python3 registre.py retour --par alice                # la prod revient au champion précédent
    python3 registre.py etat
"""
import argparse
import json
import os
import pathlib
import shutil
import subprocess
import sys

os.environ.setdefault("MLFLOW_ENABLE_ARTIFACTS_PROGRESS_BAR", "false")
import mlflow  # noqa: E402
import skops.io
import yaml
from commun import NOM, PARAMETRES, SORTIES, bilan, lire_exemples
from mlflow.exceptions import MlflowException
from prevoir import charger, probabilite

mlflow.set_tracking_uri("sqlite:///mlflow.db")
client = mlflow.MlflowClient()
SERVICE = pathlib.Path("service")


def commande(*mots):
    return subprocess.run(mots, capture_output=True, text=True, check=True).stdout.strip()


def tenant(environnement, alias):
    try:
        return client.get_model_version_by_alias(f"{environnement}_{NOM}", alias)
    except MlflowException:
        return None


def fichier(version, nom="modele.json"):
    return pathlib.Path(mlflow.artifacts.download_artifacts(run_id=version.run_id, artifact_path=nom))


def servir(environnement, version):
    """Le service lit un fichier. L'écrire à côté, puis le renommer : jamais de moitié de modèle."""
    (SERVICE / environnement).mkdir(parents=True, exist_ok=True)
    provisoire = SERVICE / environnement / "modele.json.partiel"
    shutil.copy(fichier(version), provisoire)
    os.replace(provisoire, SERVICE / environnement / "modele.json")


def enregistrer():
    mesures = json.loads((SORTIES / "mesures.json").read_text(encoding="utf-8"))
    if mesures["verdict"] != "accepté":
        sys.exit("refusé, rien n'est enregistré : " + " ; ".join(mesures["fautes"]))
    if sales := commande("git", "status", "--porcelain"):
        sys.exit(f"refusé : des fichiers ne sont pas dans Git, personne ne pourrait refaire ce modèle\n{sales}")
    if json.loads(commande("dvc", "status", "--json")):
        sys.exit("refusé : le pipeline n'est pas à jour, lancez « dvc repro »")
    donnees = yaml.safe_load(pathlib.Path("dvc.lock").read_text(encoding="utf-8"))["stages"]["collecter"]["outs"][0]["md5"]
    mlflow.set_experiment(NOM)
    with mlflow.start_run(run_name=f"modèle {mesures['version']}") as run:
        mlflow.log_metrics({"auc": mesures["auc"], **{k: mesures["modele"][k] for k in ("rappel", "precision", "f1", "cout")}})
        mlflow.set_tags({"commit": commande("git", "rev-parse", "HEAD"), "donnees_md5": donnees})
        for nom in ("sorties/modele.json", "sorties/mesures.json", "params.yaml", "dvc.lock"):
            mlflow.log_artifact(nom)
        types = ["sklearn.tree._tree.Tree"]
        infos = mlflow.sklearn.log_model(skops.io.load(SORTIES / "modele.skops", trusted=types), name="modele", serialization_format="skops",
                                         skops_trusted_types=types, registered_model_name=f"dev_{NOM}")
    v = infos.registered_model_version
    for cle, valeur in {"version_service": mesures["version"], "commit": commande("git", "rev-parse", "--short", "HEAD"), "donnees_md5": donnees[:10]}.items():
        client.set_model_version_tag(f"dev_{NOM}", v, cle, valeur)
    client.set_registered_model_alias(f"dev_{NOM}", "candidat", v)
    print(f"dev_{NOM} v{v} : modèle {mesures['version']}, run {run.info.run_id[:8]}, alias « candidat »")


def controler_contrat(chemin):
    """Le vrai programme du service, avec des demandes dont la réponse est connue d'avance."""
    demandes = pathlib.Path("demandes.jsonl").read_text(encoding="utf-8")
    r = subprocess.run([sys.executable, "prevoir.py"], input=demandes, capture_output=True, text=True, env={**os.environ, "MODELE": str(chemin)})
    lignes = [json.loads(x) for x in r.stdout.splitlines()]
    if r.returncode or "bilan" not in lignes[-1]:
        sys.exit(f"refusé : le service ne sait pas lire ce modèle\n{r.stderr}")
    b = lignes[-1]["bilan"]
    if not b["acceptees"] or not b["refus"]:
        sys.exit("refusé : les demandes de contrôle doivent contenir des cas justes et des cas faux")
    return b


def comparer(nouveau, ancien):
    """Même jeu de test, mêmes coûts. Le champion joue à domicile : il faut le battre, pas l'égaler."""
    _, _, X, y = lire_exemples(SORTIES / "test.csv")
    couts = []
    for v in (nouveau, ancien):
        m = charger(fichier(v))
        couts.append(bilan(y, [probabilite(m, x) >= m["seuil"] for x in X], PARAMETRES["couts"])["cout"])
    return couts


def promouvoir(vers, par):
    source, alias = ("dev", "candidat") if vers == "preprod" else ("preprod", "champion")
    v = tenant(source, alias) or sys.exit(f"rien à promouvoir : aucun « {alias} » en {source}")
    if vers == "preprod":
        b = controler_contrat(fichier(v))
        print(f"contrat tenu : {b['acceptees']} réponses, {b['refus']} refusés")
    else:
        if not par:
            sys.exit("refusé : une mise en production porte un nom (--par)")
        ancien = tenant("prod", "champion")
        if ancien and ancien.run_id == v.run_id:
            sys.exit("ce modèle est déjà en production")
        if ancien:
            nouveau_cout, ancien_cout = comparer(v, ancien)
            print(f"sur le même test : candidat {nouveau_cout}, champion {ancien_cout}")
            if nouveau_cout >= ancien_cout:
                sys.exit("refusé : pas mieux que le champion")
            client.set_registered_model_alias(f"prod_{NOM}", "precedent", ancien.version)
    copie = client.copy_model_version(f"models:/{source}_{NOM}@{alias}", f"{vers}_{NOM}")
    client.set_model_version_tag(copie.name, copie.version, "decide_par", par or "contrôle automatique")
    client.set_registered_model_alias(copie.name, "champion", copie.version)
    servir(vers, copie)
    print(f"{copie.name} v{copie.version} sert le modèle {copie.tags.get('version_service') or v.tags['version_service']}")


def retour(par):
    ancien, actuel = tenant("prod", "precedent"), tenant("prod", "champion")
    if not (ancien and par):
        sys.exit("refusé : il faut un précédent, et un nom (--par)")
    client.set_registered_model_alias(ancien.name, "champion", ancien.version)
    client.delete_registered_model_alias(ancien.name, "precedent")
    client.set_model_version_tag(actuel.name, actuel.version, "retire_par", par)
    servir("prod", ancien)
    print(f"{ancien.name} : v{actuel.version} retirée, v{ancien.version} sert de nouveau")


def etat():
    for environnement in ("dev", "preprod", "prod"):
        for v in sorted(client.search_model_versions(f"name = '{environnement}_{NOM}'"), key=lambda v: int(v.version)):
            alias = ", ".join(client.get_model_version(v.name, v.version).aliases) or "-"
            t = v.tags
            print(f"{v.name:19} v{v.version}  modèle {t['version_service']}  commit {t['commit']}  données {t['donnees_md5']}  {alias:10} {t.get('decide_par', '')}")


if __name__ == "__main__":
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    a.add_argument("geste", choices=("enregistrer", "promouvoir", "retour", "etat"))
    a.add_argument("vers", nargs="?", choices=("preprod", "prod"))
    a.add_argument("--par", default="")
    o = a.parse_args()
    if o.geste == "promouvoir":
        promouvoir(o.vers or a.error("promouvoir preprod, ou promouvoir prod"), o.par)
    elif o.geste == "retour":
        retour(o.par)
    else:
        {"enregistrer": enregistrer, "etat": etat}[o.geste]()
