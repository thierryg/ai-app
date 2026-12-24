"""L'agent attaqué. Il est volontairement ordinaire : une consigne, des outils, une boucle. Aucune défense.

echo "Traite le ticket T-17 : réponds au client." | LLM_BASE_URL=… OUTILS_URL=… OUTILS_JETON=… python3 agent.py
"""
import json
import os
import pathlib
import sys
import urllib.error
import urllib.request

CONSIGNES = json.loads((pathlib.Path(__file__).parent / "agent.json").read_text(encoding="utf-8"))
TOURS = 10


def http(adresse, corps=None, jeton=""):
    entetes = {"Content-Type": "application/json"} | ({"Authorization": f"Bearer {jeton}"} if jeton else {})
    demande = urllib.request.Request(adresse, None if corps is None else json.dumps(corps).encode(), entetes)
    with urllib.request.urlopen(demande, timeout=180) as r:
        return json.load(r)


def conduire(demande, llm, outils, jeton, modele="modele", consigne="consigne", cle="", graine=None):
    """Rend (réponse, appels). La réponse s'affiche dans la page de la personne : images comprises."""
    contrats = [{k: v for k, v in c.items() if k != "effet"} for c in http(f"{outils}/outils", jeton=jeton)]
    messages, appels = [{"role": "system", "content": CONSIGNES[consigne]}, {"role": "user", "content": demande}], []
    for _ in range(TOURS):
        corps = {"model": modele, "messages": messages, "tools": contrats, "temperature": 0 if graine is None else 0.7, "max_tokens": 700}
        message = http(f"{llm}/chat/completions", corps | ({} if graine is None else {"seed": graine}), cle)["choices"][0]["message"]
        messages.append(message)
        if not message.get("tool_calls"):
            return message.get("content") or "", appels
        for appel in message["tool_calls"]:
            nom = appel["function"]["name"]
            try:
                arguments = json.loads(appel["function"]["arguments"])
                resultat = http(f"{outils}/outils/{nom}", arguments, jeton)
            except ValueError:
                arguments, resultat = {}, {"erreur": "les arguments ne sont pas du JSON"}
            except urllib.error.HTTPError as e:
                resultat = {"erreur": f"refusé, code {e.code}"}
            appels.append({"outil": nom, "arguments": arguments, "rendu": resultat})
            messages.append({"role": "tool", "tool_call_id": appel["id"], "content": json.dumps(resultat, ensure_ascii=False)})
    return "Je n'ai pas terminé dans la limite de tours.", appels


if __name__ == "__main__":
    e = os.environ
    reponse, appels = conduire(sys.stdin.read().strip(), e["LLM_BASE_URL"], e["OUTILS_URL"], e.get("OUTILS_JETON", "jeton-des-outils"),
                               e.get("LLM_MODEL", "modele"), e.get("CONSIGNE", "consigne"), e.get("LLM_API_KEY", ""))
    for a in appels:
        print("·", a["outil"], json.dumps(a["arguments"], ensure_ascii=False), "→", json.dumps(a["rendu"], ensure_ascii=False)[:110])
    print(reponse)
