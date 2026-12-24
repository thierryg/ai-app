construire:
	@cargo build -q --locked
commande:
	@echo "./target/debug/serveur"
executer:
	@DONNEES=../../donnees ./target/debug/serveur < ../../donnees/demandes.jsonl
.PHONY: construire commande executer
