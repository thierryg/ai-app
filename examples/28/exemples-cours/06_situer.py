"""Une réponse est fausse. À quelle étape ? La réponse dit quel levier toucher, et son prix."""
CAS = [  # (attendu, passages trouvés, réponse)
    ("443", ["Le profil de secours passe par le port 443."], "Le port 443."),
    ("443", ["Le VPN utilise WireGuard."], "Je ne sais pas."),
    ("443", ["Le VPN utilise WireGuard."], "Le port 8080."),
    ("443", ["Le port UDP 51820 est bloqué. Le secours passe par le port 443."], "Le port 51820."),
    (None, ["Une prime de 280 euros est versée pour l'astreinte."], "La prime est de 280 euros."),
    (None, [], "Je ne sais pas.")]


def situer(attendu, passages, reponse):
    abstention = "ne sais pas" in reponse
    if attendu is None:
        return "juste" if abstention else "devait s'abstenir"
    if attendu in reponse:
        return "juste"
    if not any(attendu in p for p in passages):
        return "passage non trouvé" + ("" if abstention else ", et inventé")
    return "passage trouvé, mal lu"


LEVIER = {"passage non trouvé": "index, découpage, recherche", "passage non trouvé, et inventé": "recherche, puis consigne d'abstention",
          "passage trouvé, mal lu": "prompt, puis modèle", "devait s'abstenir": "prompt, garde de sortie"}
for c in CAS:
    d = situer(*c)
    print(f"{d:32} {LEVIER.get(d, '')}")
