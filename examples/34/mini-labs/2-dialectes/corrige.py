"""Corrigé : consigne à part, appels en blocs, résultats regroupés dans un message utilisateur."""
import json


def vers_messages(modele, messages, max_jetons=1024):
    consignes, sortie = [], []
    for message in messages:
        role, contenu = message["role"], message.get("content")
        if role == "system":
            consignes.append(contenu)
        elif role == "tool":
            bloc = {"type": "tool_result", "tool_use_id": message["tool_call_id"], "content": contenu}
            precedent = sortie[-1] if sortie else None
            # Des résultats parallèles doivent partir ensemble, dans un seul message.
            if precedent and precedent["role"] == "user" and isinstance(precedent["content"], list):
                precedent["content"].append(bloc)
            else:
                sortie.append({"role": "user", "content": [bloc]})
        elif message.get("tool_calls"):
            blocs = [{"type": "text", "text": contenu}] if contenu else []
            blocs += [{"type": "tool_use", "id": a["id"], "name": a["function"]["name"],
                       "input": json.loads(a["function"]["arguments"])} for a in message["tool_calls"]]
            sortie.append({"role": "assistant", "content": blocs})
        else:
            sortie.append({"role": role, "content": contenu})
    demande = {"model": modele, "max_tokens": max_jetons, "messages": sortie}
    if consignes:
        demande["system"] = "\n".join(consignes)
    return demande
