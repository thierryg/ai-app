construire:
	@cargo build -q --locked
commande:
	@echo "./target/debug/prevoir"
executer: construire
	@MODELE=../../donnees/modele.json ./target/debug/prevoir < ../../donnees/demandes.jsonl
.PHONY: construire commande executer
