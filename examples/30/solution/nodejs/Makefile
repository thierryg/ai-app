construire:
	@node --check veilleur.mjs
commande:
	@echo "node veilleur.mjs"
executer:
	@echo '{"bilan": true}' | TOPOLOGIE=$${TOPOLOGIE:-../../donnees/topologie.json} node veilleur.mjs
.PHONY: construire commande executer
