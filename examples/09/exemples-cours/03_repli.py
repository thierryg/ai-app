"""Un fournisseur ne répond plus. Combien d'attente ajoute le repli, avec ou sans mise au repos ? Temps simulé."""

DELAI, REPONSE, REPOS = 5.0, 1.0, 30.0


def simuler(echecs_max, requetes=60, intervalle=1.0):
    """Une requête par seconde. Le principal est en panne : chaque essai coûte tout le délai."""
    echecs, fin_repos, durees = 0, 0.0, []
    for numero in range(requetes):
        instant, duree = numero * intervalle, REPONSE
        if instant >= fin_repos:
            duree += DELAI
            echecs += 1
            if echecs >= echecs_max:
                fin_repos = instant + DELAI + REPOS
        durees.append(duree)
    return durees


if __name__ == "__main__":
    for nom, maximum in (("repli seul", 10**9), ("repli et repos après 3 échecs", 3)):
        d = simuler(maximum)
        print(f"{nom:30} attente moyenne {sum(d) / len(d):.1f} s   requêtes ralenties {sum(x > REPONSE for x in d)}/60")
