# À compléter. OPA reçoit la demande, et rend « permis » et « raisons ».
package agent

default permis := false

permis if count(raisons) == 0

raisons contains "role" if not input.outil in data.roles[input.session.role]

raisons contains "lecture_seule" if {
	input.session.lecture_seule
	data.effets[input.outil]
}

# Cette règle semble juste. Que se passe-t-il si l'agent n'envoie pas « client » du tout ?
raisons contains "portee" if {
	input.outil == "lire_client"
	input.arguments.client != input.session.client
}

# À FAIRE : la commande appartient au dossier ; le montant ; l'approbation après un texte extérieur.
