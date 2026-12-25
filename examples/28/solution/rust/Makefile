construire:
	@cargo build -q --locked
commande:
	@echo "./target/debug/relais ../../donnees/relais.json"
executer:
	@echo '{"etat": true}' | ./target/debug/relais ../../donnees/relais.json
.PHONY: construire commande executer
