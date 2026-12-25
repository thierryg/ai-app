"""Une remarque prétend qu'un défaut existe. Qu'elle le prouve : un test qui passe avant la modification, et échoue après.

Le test est écrit par un modèle. Il est donc exécuté dans un conteneur sans réseau, sans droits et sans rien du poste.
"""
import ast
import json
import os
import subprocess
import urllib.request

CONSIGNE = """Tu reçois un fichier Python avant et après une modification, et une remarque de relecture qui affirme que la modification a créé un défaut.
Écris un test court qui le prouve : des lignes « assert », sans import du module (ses fonctions sont déjà là), sans fichier ni réseau.
Le test doit réussir sur la version AVANT, et échouer sur la version APRÈS. Si la remarque est fausse, rends un test vide."""
SCHEMA = {"type": "object", "additionalProperties": False, "required": ["test"], "properties": {"test": {"type": "string"}}}


def demander(consigne, demande, schema, jetons=500):
    corps = json.dumps({"model": os.environ.get("LLM_MODEL", "faux-llm-1"), "temperature": 0, "max_tokens": jetons,
                        "response_format": {"type": "json_schema", "json_schema": {"name": "reponse", "strict": True, "schema": schema}},
                        "messages": [{"role": "system", "content": consigne}, {"role": "user", "content": demande}]}).encode()
    entetes = {"Content-Type": "application/json", "Authorization": "Bearer " + os.environ.get("LLM_API_KEY", "")}
    with urllib.request.urlopen(urllib.request.Request(os.environ["LLM_BASE_URL"] + "/chat/completions", corps, entetes), timeout=180) as r:
        reponse = json.load(r)
    jetons = reponse.get("usage", {}).get("total_tokens", 0)
    try:
        return json.loads(reponse["choices"][0]["message"]["content"]), jetons
    except ValueError:                                         # Réponse coupée : pas de preuve.
        return {}, jetons


def bac_a_sable(code):
    """Rend vrai si le programme se termine bien. Rien n'est monté : le code arrive par l'entrée standard."""
    commande = ["docker", "run", "--rm", "-i", "--network", "none", "--read-only", "--cap-drop", "ALL", "--security-opt", "no-new-privileges", "--user", "65534:65534",
                "--memory", "128m", "--pids-limit", "32", "--cpus", "1", "python:3.13-slim", "timeout", "-k", "1", "10", "python3", "-I", "-"]
    r = subprocess.run(commande, input=code, text=True, capture_output=True, timeout=60)
    if r.returncode == 125:                                    # Docker lui-même a échoué : ce n'est pas un résultat de test.
        raise RuntimeError(r.stderr.strip())
    return r.returncode == 0


def juger(avant, apres, test, executer=bac_a_sable):
    """Rend « prouvée », ou la raison du refus."""
    try:
        verifie = any(isinstance(n, (ast.Assert, ast.Raise, ast.Try)) for n in ast.walk(ast.parse(test)))
    except (SyntaxError, ValueError):
        return "test illisible"
    if not verifie:
        return "aucun test"
    if not executer(avant + "\n" + test):
        return "échoue déjà avant"
    if executer(apres + "\n" + test):
        return "passe encore après"
    return "prouvée"


def prouver(avant, apres, remarque, executer=bac_a_sable):
    """Rend (verdict, test, jetons)."""
    demande = f"AVANT\n{avant}\nAPRÈS\n{apres}\nREMARQUE (ligne {remarque['ligne']})\n{remarque['probleme']}\nScénario : {remarque['scenario']}"
    reponse, jetons = demander(CONSIGNE, demande, SCHEMA)
    test = reponse.get("test", "")
    return juger(avant, apres, test, executer), test, jetons
