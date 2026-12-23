"""Un appel d'outil, message par message. Le « modèle » est ici un texte écrit d'avance."""
import json

HEURES = {"Paris": "14:05", "Tokyo": "22:05"}


def heure(ville):                                   # Une fonction ordinaire. Le modèle ne la voit jamais.
    return {"heure": HEURES[ville]}


messages = [{"role": "user", "content": "Quelle heure est-il à Tokyo ?"}]

# 1. Le modèle répond. Il n'a rien exécuté : il a écrit du texte, rangé dans un champ particulier.
messages.append({"role": "assistant", "content": None, "tool_calls": [
    {"id": "a1", "type": "function", "function": {"name": "heure", "arguments": '{"ville": "Tokyo"}'}}]})

# 2. Votre programme décide, exécute, puis répond avec le même identifiant.
for appel in messages[-1]["tool_calls"]:
    arguments = json.loads(appel["function"]["arguments"])      # Un texte, pas un objet.
    messages.append({"role": "tool", "tool_call_id": appel["id"], "content": json.dumps(heure(**arguments))})

# 3. Second appel au modèle, avec tout l'historique. Il rédige.
messages.append({"role": "assistant", "content": "Il est 22 h 05 à Tokyo."})

for numero, m in enumerate(messages, 1):
    print(numero, f"{m['role']:10}", m.get("content") or m["tool_calls"][0]["function"])
