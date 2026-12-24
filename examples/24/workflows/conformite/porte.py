"""La porte : le dossier décrit-il encore le système que l'on va livrer ?

python3 porte.py verifier DOSSIER [--racine .] [--date AAAA-MM-JJ]       0 : ouverte, 1 : fermée, 2 : dossier illisible
python3 porte.py signer   DOSSIER --systeme NOM --par QUI [--racine .]   une personne a relu, et le dit

Chaque système du registre nomme les fichiers qui font ce qu'il est : consigne, outils, politique, version du modèle.
La signature porte sur ces fichiers, sur la ligne du registre et sur ses risques. L'un change ? Elle tombe.
"""
import argparse
import datetime
import hashlib
import json
import pathlib
import re
import subprocess
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2] / "outil"))
import controler  # noqa: E402


def empreinte(systeme, risques, racine):
    """Rend (empreinte, fichiers introuvables)."""
    h, absents = hashlib.sha256(), []
    siens = [r for r in risques if r.get("systeme") == systeme.get("nom")]
    h.update(json.dumps([systeme, siens], ensure_ascii=False, sort_keys=True).encode())
    for nom in sorted(systeme.get("surveille", [])):
        fichier = controler.trouver(nom, racine)
        if not fichier:
            absents.append(nom)
            continue
        h.update(nom.encode() + b"\0" + hashlib.sha256(fichier.read_bytes()).digest())
    return h.hexdigest(), absents


def jouer(preuve):
    """Rend "" si le test passe. Un test qui ne peut pas démarrer ici ne prouve rien : la porte reste fermée, et dit pourquoi."""
    r = subprocess.run([sys.executable, "-m", "unittest", preuve.stem], cwd=preuve.parent, capture_output=True, text=True, timeout=300)
    absent = re.search(r"No module named '([\w.]+)'", r.stderr)
    return "" if r.returncode == 0 else f"impossible à jouer ici, il manque {absent[1]}" if absent else "en échec"


def signatures(dossier):
    fichier = dossier / "signatures.json"
    return json.loads(fichier.read_text(encoding="utf-8")) if fichier.exists() else {}


def examiner(dossier, racine, jour, seul=None):
    """Rend la liste des raisons de fermer la porte, hors signatures."""
    ecarts, _, _ = controler.controler(dossier, jour, racine)
    raisons = [f"forme : {nom} : {faute}" for nom, faute in ecarts]
    registre, risques = controler.lire(dossier)
    for s in registre:
        if not s.get("surveille"):
            raisons.append(f"{s.get('nom')} : aucun fichier surveillé, sa signature ne voudrait rien dire")
        raisons += [f"{s.get('nom')} : fichier surveillé introuvable : {f}" for f in empreinte(s, risques, racine)[1]]
    tests = sorted({p for r in risques if (seul is None or r.get("systeme") == seul) and str(r.get("preuve", "")).endswith(".py")
                    if (p := controler.trouver(r["preuve"], dossier, racine))})
    for p in tests:
        faute = jouer(p)
        print(f"preuve {'ROUGE' if faute else 'jouée'}  {p.name}")
        if faute:
            raisons.append(f"preuve {faute} : {p.name}")
    return raisons


def verifier(dossier, racine, jour):
    raisons = examiner(dossier, racine, jour)
    registre, risques = controler.lire(dossier)
    signees = signatures(dossier)
    for s in registre:
        signature = signees.get(s.get("nom"))
        if not signature:
            raisons.append(f"{s.get('nom')} : personne n'a signé")
        elif signature["empreinte"] != empreinte(s, risques, racine)[0]:
            raisons.append(f"{s.get('nom')} : a changé depuis la relecture de {signature['par']}, le {signature['le']}")
    return raisons


def signer(dossier, racine, jour, nom, par):
    registre, risques = controler.lire(dossier)
    systeme = next((s for s in registre if s.get("nom") == nom), None)
    if not systeme:
        return [f"{nom} : absent du registre"]
    if raisons := examiner(dossier, racine, jour, seul=nom):
        return raisons                                          # On ne signe pas un dossier incomplet.
    toutes = signatures(dossier)
    toutes[nom] = {"par": par, "le": jour.isoformat(), "empreinte": empreinte(systeme, risques, racine)[0]}
    (dossier / "signatures.json").write_text(json.dumps(toutes, ensure_ascii=False, indent=1, sort_keys=True) + "\n", encoding="utf-8")
    return []


if __name__ == "__main__":
    options = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    options.add_argument("geste", choices=("verifier", "signer"))
    options.add_argument("dossier", type=pathlib.Path)
    options.add_argument("--racine", type=pathlib.Path, default=pathlib.Path("."))
    options.add_argument("--date", type=datetime.date.fromisoformat, default=datetime.date.today())
    options.add_argument("--systeme")
    options.add_argument("--par")
    choix = options.parse_args()
    if choix.geste == "signer" and not (choix.systeme and choix.par):
        options.error("signer demande --systeme et --par")
    try:
        fautes = (verifier(choix.dossier, choix.racine, choix.date) if choix.geste == "verifier"
                  else signer(choix.dossier, choix.racine, choix.date, choix.systeme, choix.par))
    except (OSError, ValueError, AttributeError, TypeError, KeyError) as e:
        print("dossier illisible :", e, file=sys.stderr)
        sys.exit(2)
    for f in fautes:
        print("FERMÉE ", f)
    print("La porte reste fermée." if fautes else "La porte s'ouvre." if choix.geste == "verifier" else f"Signé par {choix.par}.")
    sys.exit(bool(fautes))
