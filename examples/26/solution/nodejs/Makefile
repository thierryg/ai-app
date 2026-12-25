construire:
	@node --check prevoir.mjs
commande:
	@echo "node prevoir.mjs"
executer: construire
	@MODELE=../../donnees/modele.json node prevoir.mjs < ../../donnees/demandes.jsonl
.PHONY: construire commande executer
