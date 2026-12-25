construire:
	@node --check trier.mjs
commande:
	@echo "node trier.mjs"
executer: construire
	@TEST=../../donnees/test.jsonl node trier.mjs < ../../donnees/brut.jsonl
.PHONY: construire commande executer
