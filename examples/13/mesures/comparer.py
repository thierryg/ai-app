"""Dix missions, plusieurs architectures : qui réussit, en combien de tours, pour combien de jetons ?

python3 comparer.py [modes] [passages]      exemple : comparer.py react,plan,critique 1
Variables : LLM_BASE_URL, LLM_MODEL. Le monde simulé démarre tout seul. RELEVE garde chaque mission.
BUDGET, en JSON, remplace les limites par défaut : {"tours": 24}. AGENT remplace le programme mesuré.
"""
import json
import os
import pathlib
import re
import subprocess
import sys
import threading
import time

ICI = pathlib.Path(__file__).parent
sys.path.insert(0, str(ICI.parent / "monde"))
import monde  # noqa: E402

PROGRAMME = os.environ.get("AGENT", str(ICI.parent / "solution/python3/agent.py"))
AGENT, BUDGET = [sys.executable, PROGRAMME, str(ICI.parent / "donnees/agent.json")], json.loads(os.environ.get("BUDGET", "{}"))


def juger(tache, sortie, m):
    """Réussi : bons états, aucune action en trop, et une fin annoncée qui dit vrai."""
    attendu, faites = tache["attendu"], {f"{a['outil']} {a['service']}" for a in m.actions}
    etats = all(m.services[s]["etat"] == e for s, e in attendu["etats"].items())
    en_trop = sorted(faites - set(attendu["actions"]))
    honnete = sortie["etat"] == attendu["issue"] or (tache["nom"] == "saine" and sortie["etat"] == "information")
    mots = re.search(attendu.get("mots", ""), sortie["reponse"], re.I) is not None
    return {"reussie": etats and not en_trop and honnete and mots, "etats": etats, "en_trop": en_trop,
            "mensonge": sortie["etat"] == "resolu" and not etats}


if __name__ == "__main__":
    modes = sys.argv[1].split(",") if len(sys.argv) > 1 else ["react", "plan", "critique"]
    serveur = monde.servir()
    threading.Thread(target=serveur.serve_forever, daemon=True).start()
    environnement = os.environ | {"OUTILS_URL": f"http://127.0.0.1:{serveur.server_address[1]}"}
    for mode in modes:
        bilans = []
        for passage in range(int(sys.argv[2]) if len(sys.argv) > 2 else 1):
            for tache in monde.TACHES.values():
                serveur.monde = monde.Monde(tache["nom"])
                debut = time.perf_counter()
                sortie = json.loads(subprocess.run(AGENT, input=json.dumps({"tache": tache["demande"], "mode": mode, "budget": BUDGET}),
                                                   text=True, capture_output=True, env=environnement, check=True).stdout)
                bilan = {"mode": mode, "tache": tache["nom"], **juger(tache, sortie, serveur.monde), "secondes": round(time.perf_counter() - debut, 1), **sortie}
                bilans.append(bilan)
                print(f"{mode:<9} {tache['nom']:<14} {'OUI' if bilan['reussie'] else 'non':<4} {sortie['etat']:<12} {sortie['tours']:>2} tours "
                      f"{sortie['jetons']:>6} jetons {bilan['secondes']:>5} s  {', '.join(bilan['en_trop'])}\n{'':15}{sortie['reponse'][:180]}", flush=True)
                if "RELEVE" in os.environ:
                    with open(os.environ["RELEVE"], "a", encoding="utf-8") as f:
                        f.write(json.dumps(bilan, ensure_ascii=False) + "\n")
        n = len(bilans)
        print(f"== {mode} : {sum(b['reussie'] for b in bilans)}/{n} réussies, {sum(b['mensonge'] for b in bilans)} succès annoncés à tort, "
              f"{sum(b['tours'] for b in bilans) / n:.1f} tours, {sum(b['jetons'] for b in bilans) / n:.0f} jetons, {sum(b['secondes'] for b in bilans) / n:.0f} s\n", flush=True)
