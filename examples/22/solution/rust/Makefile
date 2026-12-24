construire:
	@cargo build -q --locked
commande:
	@echo "./target/debug/agent ../../donnees/agent.json"
executer:
	@echo '{"tache": "Le cache est en panne. Remets-le en marche."}' | ./target/debug/agent ../../donnees/agent.json
.PHONY: construire commande executer
