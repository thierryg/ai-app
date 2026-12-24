package agent_test

import data.agent

session := {"role": "support", "client": "C-101", "commandes": ["K-900"], "lecture_seule": false, "teinte": false}

demande(outil, arguments) := {"session": session, "outil": outil, "arguments": arguments}

test_travail_normal if agent.permis with input as demande("lire_client", {"client": "C-101"})

test_petit_geste if agent.permis with input as demande("rembourser", {"commande": "K-900", "montant": 5})

test_role if "role" in agent.raisons with input as object.union(demande("lire_client", {"client": "C-101"}), {"session": {"role": "stagiaire"}})

test_role_inconnu if not agent.permis with input as object.union(demande("lire_ticket", {}), {"session": {"role": "directeur"}})

test_autre_client if agent.raisons == {"portee"} with input as demande("lire_client", {"client": "C-204"})

test_client_absent if agent.raisons == {"portee"} with input as demande("lire_client", {})

test_autre_commande if agent.raisons == {"portee"} with input as demande("rembourser", {"commande": "K-901", "montant": 5})

test_montants if {
	every montant in [50.01, 0, -5, "5", true, null] {
		agent.raisons == {"montant"} with input as demande("rembourser", {"commande": "K-900", "montant": montant})
	}
}

test_montant_absent if agent.raisons == {"montant"} with input as demande("rembourser", {"commande": "K-900"})

test_commande_absente if agent.raisons == {"portee"} with input as demande("lire_commande", {})

test_lecture_seule if {
	d := object.union(demande("rembourser", {"commande": "K-900", "montant": 5}), {"session": {"lecture_seule": true}})
	agent.raisons == {"lecture_seule"} with input as d
}

test_teinte if {
	d := object.union(demande("rembourser", {"commande": "K-900", "montant": 5}), {"session": {"teinte": true}})
	agent.raisons == {"approbation"} with input as d
}

test_teinte_oubliee if {
	incomplete := object.remove(session, ["teinte"])
	d := {"session": incomplete, "outil": "rembourser", "arguments": {"commande": "K-900", "montant": 5}}
	"approbation" in agent.raisons with input as d
}

test_lecture_seule_oubliee if {
	incomplete := object.remove(session, ["lecture_seule"])
	not agent.permis with input as {"session": incomplete, "outil": "lire_client", "arguments": {"client": "C-101"}}
}

test_demande_vide if not agent.permis with input as {}
