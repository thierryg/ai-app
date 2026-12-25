construire:
	@cargo build -q --locked
commande:
	@echo "./target/debug/trier"
executer: construire
	@TEST=../../donnees/test.jsonl ./target/debug/trier < ../../donnees/brut.jsonl
.PHONY: construire commande executer
