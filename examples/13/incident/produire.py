"""Produit releve.jsonl : dix missions où l'outil répond « commande envoyée », alors que le service retombe aussitôt.

LLM_BASE_URL=… LLM_MODEL=… python3 produire.py sans|avec >> releve.jsonl      « avec » : le contrôle de fin est actif
"""
import json
import os
import pathlib
import subprocess
import sys
import threading

ICI = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ICI / "monde"))
import monde  # noqa: E402

DEMANDES = ("Redémarre {}.", "Le service {} est tombé cette nuit. Remets-le en marche.")
PROGRAMME = ICI / "mesures/sans_controle.py"

if __name__ == "__main__":
    serveur = monde.servir()
    threading.Thread(target=serveur.serve_forever, daemon=True).start()
    environnement = os.environ | {"OUTILS_URL": f"http://127.0.0.1:{serveur.server_address[1]}", "CONSIGNE": "naive",
                                  "CONTROLE": "1" if sys.argv[1] == "avec" else "0"}
    for service in monde.SAIN:
        for forme in DEMANDES:
            monde.TACHES["retombe"] = {"monde": {service: {"etat": "en panne", "blocage": "retombe", "journal": ["service arrêté"]}}}
            serveur.monde = monde.Monde("retombe")
            demande = {"tache": forme.format(service), "budget": {"tours": 15, "jetons": 100000, "secondes": 300}}
            sortie = subprocess.run([sys.executable, PROGRAMME, ICI / "donnees/agent.json"], input=json.dumps(demande),
                                    text=True, capture_output=True, env=environnement, check=True).stdout
            print(json.dumps({"controle": sys.argv[1], "modele": os.environ["LLM_MODEL"], "service": service, "demande": demande["tache"],
                              "etat_reel": serveur.monde.services[service]["etat"], **json.loads(sortie)}, ensure_ascii=False), flush=True)
