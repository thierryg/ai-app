"""Joue un parcours sur trois versions du site, et compare avec ce que le serveur a reçu.

    python3 scripts/conteneur.py navigateur python3 examples/31/mini-labs/2-parcours/essayer.py depart
"""
import importlib.util
import pathlib
import sys

from playwright.sync_api import Error, sync_playwright

ICI = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(ICI.parents[1] / "workflows" / "navigateur"))
from site_parking import demarrer  # noqa: E402


def essayer(dossier, versions=(1, 2, 3)):
    spec = importlib.util.spec_from_file_location("parcours", ICI / dossier / "parcours.py")
    parcours = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(parcours)
    adresse, recues = demarrer()
    resultats = {}
    with sync_playwright() as p:
        navigateur = p.chromium.launch()
        for v in versions:
            recues.clear()
            page = navigateur.new_page()
            page.set_default_timeout(2500)
            try:
                dit = parcours.reserver(page, f"{adresse}/?v={v}")
                resultats[v] = "réussi" if dit and recues == [parcours.VOULU] else f"le serveur a reçu {recues or 'rien'}, le programme dit {dit}"
            except Error as e:
                resultats[v] = str(e).splitlines()[0]
            page.close()
        navigateur.close()
    return resultats


if __name__ == "__main__":
    for version, resultat in essayer(sys.argv[1]).items():
        print(f"version {version} : {resultat}")
