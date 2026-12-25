"""Le coût d'un projet : ce qui dépend de l'usage, ce qui n'en dépend pas, et le point où les courbes se croisent. Prix d'exemple, à remplacer."""
JETONS_LUS, JETONS_ECRITS, APPELS = 3000, 400, 2.5              # Par question. 2,5 appels : la recherche, la réponse, parfois un outil.
PRIX_LU, PRIX_ECRIT = 1.0, 5.0                                 # Par million de jetons, chez un hébergeur imaginaire.
SERVEUR, PERSONNE = 900, 45                                    # Une machine avec carte graphique, par mois ; une heure de travail.
HEURES = {"hébergé": 4, "local": 16}                           # Exploitation, par mois. La ligne que tout le monde oublie.


def question():
    return APPELS * (JETONS_LUS * PRIX_LU + JETONS_ECRITS * PRIX_ECRIT) / 1e6


def mois(questions):
    return {"hébergé": questions * question() + HEURES["hébergé"] * PERSONNE, "local": SERVEUR + HEURES["local"] * PERSONNE}


def croisement():
    return (SERVEUR + (HEURES["local"] - HEURES["hébergé"]) * PERSONNE) / question()


if __name__ == "__main__":
    print(f"une question hébergée : {question():.4f}")
    for q in (1_000, 10_000, 100_000, 200_000):
        m = mois(q)
        print(f"{q:>8} questions par mois   hébergé {m['hébergé']:7.0f}   local {m['local']:7.0f}")
    print(f"égalité à {croisement():,.0f} questions par mois".replace(",", " "))
    print(f"sans compter les heures : {SERVEUR / question():,.0f}".replace(",", " "))
