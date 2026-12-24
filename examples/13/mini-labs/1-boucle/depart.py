"""Mini-lab 1 : la boucle minimale. Le modèle est une fonction : messages → message."""
import json


def boucler(modele, outils, question, tours_max=5):
    """Rend la réponse finale, ou None si le modèle n'a pas conclu à temps."""
    messages = [{"role": "user", "content": question}]
    # À écrire : appeler le modèle, garder son message, exécuter ses appels, lui rendre les résultats, recommencer.
    # Un appel ressemble à {"id": "a1", "nom": "additionner", "arguments": {"a": 2, "b": 3}}.
    # Un résultat est un message {"role": "tool", "tool_call_id": …, "content": texte JSON}.
    return modele(messages)["content"]
