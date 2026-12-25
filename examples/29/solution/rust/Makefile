construire:
	@cargo build -q --locked
commande:
	@echo "./target/debug/superviseur"
executer:
	@echo '{"etat": true}' | POLITIQUE=$${POLITIQUE:-../../donnees/politique.json} JOURNAL=$${JOURNAL:-/dev/null} ./target/debug/superviseur
.PHONY: construire commande executer
