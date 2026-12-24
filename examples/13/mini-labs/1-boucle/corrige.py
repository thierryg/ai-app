"""Mini-lab 1 : la boucle minimale. Le modèle est une fonction : messages → message."""
import json


def boucler(modele, outils, question, tours_max=5):
    """Rend la réponse finale, ou None si le modèle n'a pas conclu à temps."""
    messages = [{"role": "user", "content": question}]
    for _ in range(tours_max):
        message = modele(messages)
        messages.append(message)
        if not message.get("tool_calls"):
            return message["content"]
        for appel in message["tool_calls"]:
            outil = outils.get(appel["nom"])
            try:
                resultat = outil(**appel["arguments"]) if outil else "erreur : outil inconnu, choisis parmi " + ", ".join(outils)
            except Exception as e:                       # Une erreur d'outil est une observation : le modèle doit la voir.
                resultat = f"erreur : {e}"
            messages.append({"role": "tool", "tool_call_id": appel["id"], "content": json.dumps(resultat, ensure_ascii=False)})
    return None
