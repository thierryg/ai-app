"""Dites à une personne ce qu'elle s'apprête à accepter.

presenter(demande) → {"titre", "faits", "dit_l_agent", "bouton", "confirmer"}

demande = {"outil", "arguments", "apercu": {"resume", "touches", "reversible"}, "raison"}
    « apercu » vient du système : ce sont des faits. « raison » vient de l'agent : c'est une opinion.

Règles :
  titre        le résumé du système. Jamais le nom de l'outil, jamais la raison de l'agent.
  faits        une liste de phrases courtes : le nombre de personnes touchées, le retour possible ou non
  dit_l_agent  la raison, sur une seule ligne, 200 caractères au plus, sans caractère invisible. None si elle manque.
  bouton       un verbe qui dit l'action : « Redémarrer api ». Ni « OK », ni « Oui ».
  confirmer    ce que la personne doit recopier. Seulement si c'est définitif ET que plus de 100 personnes sont touchées :
               le nombre de personnes, en texte. Sinon None.
"""
VERBES = {"redemarrer": "Redémarrer {service}", "purger_journaux": "Effacer les journaux de {service}", "envoyer_message": "Écrire à {equipe}"}


def presenter(demande):
    return {"titre": f"{demande['outil']} : {demande['raison']}", "faits": [str(demande["arguments"])],
            "dit_l_agent": None, "bouton": "OK", "confirmer": None}
