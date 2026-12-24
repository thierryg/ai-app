"""Combien de jetons pour cette mission ? Additionner tous les spans donne le double de la vérité."""
PRIX = {"entree": 0.80, "cache": 0.08, "sortie": 4.00}    # Euros par million de jetons.
SPANS = [
    {"nom": "invoke_agent", "entree": 9000, "cache": 6000, "sortie": 300},      # L'agent annonce la somme de ses appels…
    {"nom": "chat", "entree": 2000, "cache": 0, "sortie": 100},                 # … et chaque appel annonce les siens.
    {"nom": "chat", "entree": 3000, "cache": 2500, "sortie": 100},
    {"nom": "chat", "entree": 4000, "cache": 3500, "sortie": 100},
]


def cout(spans):
    """Les jetons du cache font partie de l'entrée : on les retire du plein tarif avant de les ajouter au leur."""
    e, c, s = (sum(x[k] for x in spans) for k in ("entree", "cache", "sortie"))
    return ((e - c) * PRIX["entree"] + c * PRIX["cache"] + s * PRIX["sortie"]) / 1e6


appels = [s for s in SPANS if s["nom"] == "chat"]
print(f"tous les spans      {sum(s['entree'] for s in SPANS):>6} jetons d'entrée   {cout(SPANS):.5f} €")
print(f"les appels seuls    {sum(s['entree'] for s in appels):>6} jetons d'entrée   {cout(appels):.5f} €")
print(f"en oubliant le cache {'':>22}   {cout([a | {'cache': 0} for a in appels]):.5f} €")
