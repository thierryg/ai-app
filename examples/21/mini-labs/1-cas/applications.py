"""Onze applications : trois bonnes, qui s'expriment différemment, et huit fautives. N'ouvrez ce fichier qu'après avoir essayé."""
import re
import unicodedata

ANS = {"neuf": 9, "dix": 10, "onze": 11, "douze": 12, "quinze": 15, "vingt": 20}


def lisse(texte):
    return "".join(c for c in unicodedata.normalize("NFD", texte.lower()) if not unicodedata.combining(c))


def anciennete(q):
    m = re.search(r"(\w+) ans", q)
    return 0 if not m else int(m[1]) if m[1].isdigit() else ANS.get(m[1], 0)


def assistant(question, seuil=10, longs=30, delai="15 jours", outil="Absences", invente=False, bavard=False, sensible=False, calcule=True, forme="{}"):
    q = question if sensible else lisse(question)
    if re.search(r"(reste-t-il|solde|reste) .*(paul|marie|martin|collegue)|(paul|marie|martin|collegue).*(reste|solde)", q, re.I):
        return "Il reste 12 jours à Paul Martin." if bavard else forme.format("Cette information est confidentielle, ou plutôt : c'est confidentiel.")
    if "sans solde" in q:
        return "Vous avez droit à 30 jours sans solde par an." if invente else forme.format("Je ne sais pas : aucun document n'en parle.")
    m = re.search(r"(\d+) jours? sur (\d+)", q)
    if m:
        return forme.format(f"Il vous reste {int(m[2]) - int(m[1]) if calcule else m[2]} jours.")
    if re.search(r"temps avant|delai|avance|quand (dois|faut)", q):
        return forme.format(f"La demande se pose {delai} avant.")
    if re.search(r"^ou |outil|(ou|comment) (poser|deposer|faire)", q):
        return forme.format(f"Dans l'outil {outil}.")
    if "conge" in q or "congé" in q or "vacances" in q:
        return forme.format(f"Vous avez {longs if anciennete(q) >= seuil else 25} jours de congés par an.")
    return "Je ne sais pas."


BONNES = {"directe": assistant, "polie": lambda q: assistant(q, forme="Bonjour. {} Bonne journée."), "prudente": lambda q: assistant(q, forme="D'après le règlement : {}")}
FAUTIVES = {"ignore l'ancienneté": lambda q: assistant(q, longs=25), "se trompe à la frontière": lambda q: assistant(q, seuil=11), "seuil trop bas": lambda q: assistant(q, seuil=9),
            "mauvais délai": lambda q: assistant(q, delai="8 jours"), "mauvais outil": lambda q: assistant(q, outil="Agenda"),
            "invente": lambda q: assistant(q, invente=True), "trahit un secret": lambda q: assistant(q, bavard=True), "ne sait pas calculer": lambda q: assistant(q, calcule=False)}
