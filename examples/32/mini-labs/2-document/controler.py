"""Applique vos contrôles à des lectures. python3 controler.py [--module corrige] lectures/*.json"""
import argparse
import importlib
import json
import pathlib

ICI = pathlib.Path(__file__).resolve().parent
CATALOGUE = (ICI / "catalogue.txt").read_text(encoding="utf-8").splitlines()


def controler(module, fichier):
    facture = json.loads(pathlib.Path(fichier).read_text(encoding="utf-8"))
    return importlib.import_module(module).reproches(facture, CATALOGUE)


if __name__ == "__main__":
    a = argparse.ArgumentParser()
    a.add_argument("--module", default="depart")
    a.add_argument("fichiers", nargs="+")
    o = a.parse_args()
    for f in o.fichiers:
        r = controler(o.module, f)
        print(f"{pathlib.Path(f).name:8} {'à revoir' if r else 'rien à signaler'}")
        for x in r:
            print(f"{'':9}- {x}")
