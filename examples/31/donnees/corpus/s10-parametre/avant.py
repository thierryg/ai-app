def resume(texte):
    return texte if len(texte) <= 20 else texte[:19] + "…"
