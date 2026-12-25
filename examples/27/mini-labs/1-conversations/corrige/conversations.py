"""Mini-lab 1, corrigé."""

BALISES = ("<|im_start|>", "<|im_end|>")
ROLES = {"client": "user", "agent": "assistant"}


def convertir(ticket, consigne):
    messages = []
    for e in ticket["echanges"]:
        if any(b in e["texte"] for b in BALISES):
            return None                                            # Le client écrirait à la place de l'assistant.
        role = ROLES.get(e["auteur"])
        if role is None:
            continue
        if messages and messages[-1]["role"] == role:
            messages[-1]["content"] += "\n" + e["texte"]
        elif messages or role == "user":
            messages.append({"role": role, "content": e["texte"]})
    while messages and messages[-1]["role"] == "user":
        messages.pop()
    return [{"role": "system", "content": consigne}, *messages] if messages else None


def masque(messages):
    return [m["role"] == "assistant" for m in messages]
