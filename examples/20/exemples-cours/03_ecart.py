"""Un workflow qui regarde l'heure lui-même. Au rejeu, l'heure a changé, et le chemin aussi."""
import tempfile

from moteur import Ecart, Moteur

faire = lambda nom: f"{nom} fait"


def fautif(ctx, heure):
    if heure() < 18:                                      # L'horloge est lue en dehors du journal.
        ctx.etape("appeler l'agence", faire, "appel")
    else:
        ctx.etape("écrire à l'agence", faire, "courriel")
    return ctx.etape("réserver", faire, "réservation")


def corrige(ctx, heure):
    if ctx.etape("heure", heure) < 18:                    # La même question, notée une fois pour toutes.
        ctx.etape("appeler l'agence", faire, "appel")
    else:
        ctx.etape("écrire à l'agence", faire, "courriel")
    return ctx.etape("réserver", faire, "réservation")


if __name__ == "__main__":
    for workflow in (fautif, corrige):
        with tempfile.TemporaryDirectory() as dossier:
            moteur = Moteur(f"{dossier}/j.sqlite")
            moteur.lancer("v-1", workflow, lambda: 17)
            moteur.base.execute("DELETE FROM journal WHERE nom = 'réserver'")     # Panne juste avant la réservation.
            try:
                print(f"{workflow.__name__:8} relancé à 19 h : {moteur.lancer('v-1', workflow, lambda: 19)}")
            except Ecart as erreur:
                print(f"{workflow.__name__:8} relancé à 19 h : {erreur}")
