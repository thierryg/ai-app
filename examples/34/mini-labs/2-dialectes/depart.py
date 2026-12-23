"""Traduire une conversation « Chat Completions » vers le format « Messages »."""


def vers_messages(modele, messages, max_jetons=1024):
    # Version de départ : elle recopie tout. Le texte simple passe, le reste non.
    return {"model": modele, "max_tokens": max_jetons, "messages": messages}
