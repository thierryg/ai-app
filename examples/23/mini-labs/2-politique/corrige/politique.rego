# La même décision que la garde, écrite dans un langage de règles. OPA reçoit la demande, et rend « permis » et « raisons ».
package agent

# Rien n'est permis par oubli.
default permis := false

permis if count(raisons) == 0

# La méthode : dire ce qui est BON dans une petite règle, puis refuser quand elle n'est pas établie.
# Si un champ manque, la petite règle est « indéfinie », donc « not » est vrai, donc on refuse.
raisons contains "role" if not role_connu

role_connu if input.outil in data.roles[input.session.role]

raisons contains "lecture_seule" if {
	data.effets[input.outil]
	not action_permise
}

raisons contains "lecture_seule" if not mode_connu

mode_connu if is_boolean(input.session.lecture_seule)

action_permise if input.session.lecture_seule == false

raisons contains "portee" if {
	input.outil == "lire_client"
	not client_du_dossier
}

client_du_dossier if input.arguments.client == input.session.client

raisons contains "portee" if {
	input.outil in {"lire_commande", "rembourser"}
	not commande_du_dossier
}

commande_du_dossier if input.arguments.commande in input.session.commandes

raisons contains "montant" if {
	input.outil == "rembourser"
	not montant_permis
}

montant_permis if {
	is_number(input.arguments.montant)
	input.arguments.montant > 0
	input.arguments.montant <= data.plafond
}

# Un texte extérieur a été lu, ou on ne le sait pas : une personne décide.
raisons contains "approbation" if {
	input.outil == "rembourser"
	not rien_lu
}

rien_lu if input.session.teinte == false
