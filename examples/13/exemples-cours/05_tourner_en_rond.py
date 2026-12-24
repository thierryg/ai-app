"""Répéter n'est pas toujours tourner en rond : ce qui compte, c'est que rien ne change."""
import collections


def detecter(trace, limite=3):
    """Même outil, mêmes arguments, même résultat, « limite » fois."""
    vus = collections.Counter()
    for tour, evenement in enumerate(trace, 1):
        vus[evenement] += 1
        if vus[evenement] == limite:
            return f"boucle au tour {tour} : {evenement[0]}"
    return "pas de boucle"


ATTENTE = [("lire_etat api", "démarrage 20 %"), ("lire_etat api", "démarrage 60 %"), ("lire_etat api", "en marche")]
ENTETEMENT = [("redemarrer base", "échec")] * 5
VALSE = [("redemarrer api", "échec"), ("lire_journal api", "base ne répond pas")] * 4
PARAPHRASE = [(f"lire_journal base, {n} lignes", "disque plein") for n in (10, 20, 30, 40, 50, 60)]

for nom, trace in (("attente", ATTENTE), ("entêtement", ENTETEMENT), ("valse à deux", VALSE), ("paraphrase", PARAPHRASE)):
    print(f"{nom:<13} {detecter(trace)}")
print("\nLa paraphrase échappe au détecteur : chaque appel diffère un peu. Seul le budget l'arrête.")
