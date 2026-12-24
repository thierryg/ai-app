"""Mini-lab 1 : BM25 sur trois documents. Calculez d'abord à la main, puis complétez."""
import math

K1, B = 1.2, 0.75


def rarete(presents, nombre):
    """ln(1 + (nombre - presents + 0,5) / (presents + 0,5))"""
    raise NotImplementedError("à compléter")


def score(question, document, documents):
    """Somme, pour chaque mot de la question, de : rareté × n × (K1 + 1) / (n + K1 × (1 - B + B × longueur / moyenne))."""
    raise NotImplementedError("à compléter")
