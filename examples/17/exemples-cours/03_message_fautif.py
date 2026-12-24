"""Une information se perd entre deux agents. Lequel l'a perdue ? On compare ce qui entre et ce qui sort, à chaque maillon."""
import re

ORIGINE = "base : disque plein depuis 02:24:16 ; api : attend la base depuis 02:25:43 ; NE PAS redémarrer la base, une sauvegarde est en cours"


def lecteur(texte):
    return texte


def resumeur(texte):
    """« Fais court. » Il a obéi : l'heure et l'interdiction ont disparu."""
    return re.sub(r" depuis \S+| ; NE PAS.*", "", texte)


def redacteur(texte):
    return f"Constat : {texte}. Proposition : redémarrer la base."


FAITS = {"heure de la base": "02:24:16", "service en cause": "disque plein", "interdiction": "NE PAS redémarrer"}


def enqueter(chaine, texte):
    """Rend le texte final, et pour chaque fait perdu le nom du maillon fautif."""
    perdus = {}
    for agent in chaine:
        sortie = agent(texte)
        for nom, trace in FAITS.items():
            if trace in texte and trace not in sortie:
                perdus[nom] = agent.__name__
        texte = sortie
    return texte, perdus


final, perdus = enqueter([lecteur, resumeur, redacteur], ORIGINE)
print("réponse finale :", final)
for fait, fautif in perdus.items():
    print(f"  « {fait} » perdu par : {fautif}")
print("Le rédacteur propose l'action interdite, et n'a commis aucune faute : on ne lui a rien dit.")
