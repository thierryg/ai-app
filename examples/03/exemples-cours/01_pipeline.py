"""Un moteur de pipeline en trente lignes : un graphe de tâches, du parallélisme, un arrêt au premier échec."""
import subprocess
import time
from concurrent.futures import ThreadPoolExecutor

PIPELINE = {
    "analyser":   {"besoins": [], "commande": "sleep 0.2"},
    "tester":     {"besoins": [], "commande": "sleep 0.3"},
    "construire": {"besoins": ["analyser", "tester"], "commande": "sleep 0.2"},
    "deployer":   {"besoins": ["construire"], "commande": "sleep 0.1"},
}


def executer(pipeline):
    etats, restantes = {}, dict(pipeline)
    with ThreadPoolExecutor() as groupe:
        while restantes:
            pretes = [n for n, t in restantes.items() if all(b in etats for b in t["besoins"])]
            if not pretes:
                raise ValueError("cycle ou besoin inconnu : " + ", ".join(restantes))
            lancees = {}
            for nom in pretes:
                tache = restantes.pop(nom)
                if all(etats[b] == "réussie" for b in tache["besoins"]):
                    lancees[nom] = groupe.submit(subprocess.run, tache["commande"], shell=True)
                else:
                    etats[nom] = "sautée"
            for nom, futur in lancees.items():
                etats[nom] = "réussie" if futur.result().returncode == 0 else "échouée"
    return etats


if __name__ == "__main__":
    debut = time.monotonic()
    print("sain   :", executer(PIPELINE), f"en {time.monotonic() - debut:.1f} s")
    rouge = {**PIPELINE, "tester": {"besoins": [], "commande": "exit 1"}}
    print("défaut :", executer(rouge))
