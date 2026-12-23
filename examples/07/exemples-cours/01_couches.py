"""Ce que le modèle lit vraiment : la question de l'utilisateur n'est qu'une petite partie du contexte."""
COUCHES = [
    ("consigne", "Tu aides les techniciens. Réponds en deux phrases. Cite la procédure utilisée.", 1),
    ("outils", '{"name": "lire_journal", "description": "Lit les dernières lignes d\'un service", "parameters": {}}', 6),
    ("exemples", "Question : le disque est plein. Réponse : videz /var/log, procédure P-12.", 5),
    ("documents", "P-31. Après une coupure, vérifier l'onduleur, puis redémarrer les serveurs dans l'ordre du plan.", 40),
    ("historique", "Et pour le serveur de secours ? Redémarrez-le en dernier, après la base.", 12),
    ("question", "Le courant est revenu, par quoi je commence ?", 1),
]

jetons = {nom: round(len(texte) * fois / 4) for nom, texte, fois in COUCHES}  # Estimation : 4 caractères par jeton.
total = sum(jetons.values())
for nom, nombre in jetons.items():
    print(f"{nom:11}{nombre:6} jetons {nombre / total:5.0%}  {'█' * round(40 * nombre / total)}")
print(f"{'total':11}{total:6} jetons")
