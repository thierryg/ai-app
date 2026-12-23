"""Un cache « par ressemblance » peut rendre la réponse d'une autre question. Ici, la ressemblance compte les mots communs."""
import collections
import math
import re


def ressemblance(a, b):
    a, b = (collections.Counter(re.findall(r"\w+", texte.lower())) for texte in (a, b))
    produit = sum(a[mot] * b[mot] for mot in a)
    return produit / math.sqrt(sum(n * n for n in a.values()) * sum(n * n for n in b.values()))


EN_CACHE = "Comment activer la double authentification sur mon compte ?"
QUESTIONS = {
    "Comment désactiver la double authentification sur mon compte ?": "autre réponse",
    "Comment activer la double authentification sur un compte partagé ?": "autre réponse",
    "Je veux mettre en place la validation en deux étapes.": "même réponse",
}

if __name__ == "__main__":
    print("en cache :", EN_CACHE)
    for question, attendu in QUESTIONS.items():
        note = ressemblance(EN_CACHE, question)
        print(f"{note:.2f}  {'SERVIE DU CACHE' if note >= 0.8 else 'envoyée au modèle':17}  attendu : {attendu:14} {question}")
