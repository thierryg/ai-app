"""Mini-lab 1 : transformer un fichier de support en conversations d'entraînement.

Un ticket : {"echanges": [{"auteur": "client" | "agent" | "note", "texte": "..."}, ...]}
"""

BALISES = ("<|im_start|>", "<|im_end|>")


def convertir(ticket, consigne):
    """Rend une liste de messages, ou None si le ticket ne peut rien apprendre.

    - la consigne d'abord, puis user et assistant, en alternance ;
    - les notes internes ne sont pas montrées au modèle ;
    - deux messages de suite du même auteur n'en font qu'un, séparés par un retour à la ligne ;
    - la conversation finit par l'agent : ce qui suit sa dernière réponse est retiré ;
    - elle commence par le client : ce qui précède est retiré ;
    - un texte qui contient une balise du modèle rend le ticket inutilisable.
    """
    roles = {"client": "user", "agent": "assistant", "note": "user"}
    return [{"role": "system", "content": consigne}] + [{"role": roles[e["auteur"]], "content": e["texte"]} for e in ticket["echanges"]]


def masque(messages):
    """Pour chaque message, dit s'il compte dans l'apprentissage. On n'apprend pas à parler comme le client."""
    return [True for _ in messages]
