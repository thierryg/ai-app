construire:
	@node --check superviseur.mjs
commande:
	@echo "node superviseur.mjs"
executer:
	@echo '{"etat": true}' | POLITIQUE=$${POLITIQUE:-../../donnees/politique.json} JOURNAL=$${JOURNAL:-/dev/null} node superviseur.mjs
.PHONY: construire commande executer
