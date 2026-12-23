"""Pilote la gateway : deux équipes, un budget, un cache, une panne. Lancez d'abord docker compose up -d --build --wait."""
import json
import pathlib
import re
import subprocess
import time
import urllib.error
import urllib.request

ICI = pathlib.Path(__file__).resolve().parent
REGLAGES = dict(re.findall(r"(?m)^(\w+)=(.*)$", (ICI / ".env").read_text()))
BASE, MAITRE = "http://127.0.0.1:" + REGLAGES.get("PORT_GATEWAY", "4000"), REGLAGES["LITELLM_MASTER_KEY"]


def appeler(chemin, cle, corps=None):
    requete = urllib.request.Request(BASE + chemin, corps and json.dumps(corps).encode(),
                                     {"Authorization": f"Bearer {cle}", "Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(requete, timeout=60) as reponse:
            return reponse.status, reponse.headers, json.load(reponse)
    except urllib.error.HTTPError as erreur:
        return erreur.code, erreur.headers, json.load(erreur)


def demander(cle, texte, **options):
    debut = time.monotonic()
    code, entetes, corps = appeler("/v1/chat/completions", cle, {"model": "standard", "max_tokens": 50, **options,
                                                                "messages": [{"role": "user", "content": texte}]})
    duree = (time.monotonic() - debut) * 1000
    resume = corps["choices"][0]["message"]["content"][:30] if code == 200 else corps["error"]["message"][:110]
    print(f"  {code}  {duree:5.0f} ms  groupe={entetes.get('x-litellm-model-group')}  "
          f"coût={entetes.get('x-litellm-response-cost')}  {resume}")
    return code


def compose(*arguments):
    subprocess.run(["docker", "compose", *arguments], cwd=ICI, check=True, capture_output=True)


def equipe(nom, budget, modeles):
    _, _, creee = appeler("/team/new", MAITRE, {"team_alias": nom, "max_budget": budget, "budget_duration": "1d", "models": modeles})
    _, _, cle = appeler("/key/generate", MAITRE, {"team_id": creee["team_id"], "key_alias": f"{nom}-{time.time_ns()}", "rpm_limit": 30})
    return creee["team_id"], cle["key"]


if __name__ == "__main__":
    support, cle_support = equipe("support", 1.0, ["standard", "secours"])
    ventes, cle_ventes = equipe("ventes", 0.0005, ["standard"])
    print("1. appel ordinaire")
    demander(cle_support, "Bonjour")
    print("2. clé inconnue, puis modèle interdit")
    demander("sk-inconnue", "Bonjour")
    demander(cle_ventes, "Bonjour", model="secours")
    print("3. même question deux fois, cache demandé")
    for _ in range(2):
        demander(cle_support, "Quels sont vos horaires ?", cache={"use-cache": True})
    print("4. le fournisseur principal s'arrête")
    compose("stop", "principal")
    for numero in range(4):
        demander(cle_support, f"Question {numero}")
    print("   la même panne, vue par une équipe qui n'a pas droit au modèle de secours")
    demander(cle_ventes, "Question")
    compose("start", "principal")
    time.sleep(12)          # Le temps de repos du fournisseur.
    print("5. budget de l'équipe ventes : 0,0005 $")
    for numero in range(8):
        if demander(cle_ventes, f"Argumentaire {numero} " + "très détaillé " * 40) != 200:
            break
        time.sleep(1)
    time.sleep(12)          # Les dépenses sont écrites en base par lots.
    print("6. dépense par équipe")
    for nom, identifiant in (("support", support), ("ventes", ventes)):
        infos = appeler(f"/team/info?team_id={identifiant}", MAITRE)[2]["team_info"]
        print(f"  {nom:8} {infos['spend']:.6f} $ sur {infos['max_budget']} $")
