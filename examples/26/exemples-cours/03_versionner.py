"""DVC en quarante lignes : une empreinte pour chaque entrée, et l'on ne refait que ce qui a changé."""
import hashlib
import json
import pathlib
import shutil
import tempfile

ici = pathlib.Path(tempfile.mkdtemp())
cache, verrou = ici / "cache", ici / "verrou.json"
cache.mkdir()


def empreinte(chemin):
    return hashlib.md5(chemin.read_bytes()).hexdigest()


def etape(nom, entrees, sortie, travail):
    verrous = json.loads(verrou.read_text()) if verrou.exists() else {}
    maintenant = {e.name: empreinte(e) for e in entrees}
    ancien = verrous.get(nom, {})
    if ancien.get("entrees") == maintenant and (cache / ancien["sortie"]).exists():
        shutil.copy(cache / ancien["sortie"], sortie)          # Déjà fait un jour avec ces entrées : on reprend le résultat.
        print(f"   {nom:10} inchangé")
        return
    travail()
    shutil.copy(sortie, cache / empreinte(sortie))
    verrous[nom] = {"entrees": maintenant, "sortie": empreinte(sortie)}
    verrou.write_text(json.dumps(verrous, indent=1))
    print(f"   {nom:10} exécuté    {empreinte(sortie)[:8]}")


donnees, reglage, propre, modele = (ici / n for n in ("mesures.csv", "seuil.txt", "propre.csv", "modele.txt"))


def tout():
    etape("nettoyer", [donnees], propre, lambda: propre.write_text("\n".join(sorted(set(donnees.read_text().split())))))
    etape("entraîner", [propre, reglage], modele, lambda: modele.write_text(f"{len(propre.read_text().split())} lignes, seuil {reglage.read_text()}"))


donnees.write_text("83\n91\n67\n91")
reglage.write_text("0.5")
for titre, geste in (("premier passage", lambda: None), ("rien n'a changé", lambda: None), ("le réglage change", lambda: reglage.write_text("0.3")),
                     ("une ligne en double de plus : le fichier propre est le même", lambda: donnees.write_text("83\n91\n67\n91\n83"))):
    geste()
    print(titre)
    tout()
shutil.rmtree(ici)
